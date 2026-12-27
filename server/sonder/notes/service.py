"""The public side of the notes module."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.database.service import Database, Job, queue_job
from sonder.notes import repository
from sonder.notes.paragraphs import paragraphs_in
from sonder.notes.schemas import (
    NOTE_SAVED_JOB,
    Change,
    InvalidContentError,
    NewNote,
    Note,
    NoteError,
    NoteExistsError,
    NoteNotFoundError,
    NoteSaved,
    Paragraph,
    Saved,
    UnknownBaseError,
    Version,
    VersionIdReusedError,
)
from sonder.notes.tables import ObjectVersionRow

__all__ = [
    "NOTE_SAVED_JOB",
    "Change",
    "InvalidContentError",
    "NewNote",
    "Note",
    "NoteError",
    "NoteExistsError",
    "NoteNotFoundError",
    "NoteSaved",
    "Notes",
    "Paragraph",
    "Saved",
    "UnknownBaseError",
    "Version",
    "VersionIdReusedError",
]


class Notes:
    """Creates, saves and reads notes."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def create(self, new: NewNote) -> Version:
        """Store a new note. Sending the same one again changes nothing."""
        paragraphs = paragraphs_in(new.content)
        async with self._database.transaction() as session:
            await repository.add_note_if_new(session, new.note_id)
            await repository.lock_note(session, new.note_id)
            stored = await repository.version_by_id(session, new.version_id)
            if stored is not None:
                _check_same(stored, new, based_on_id=None)
                return _to_version(stored)
            if await repository.latest_version(session, new.note_id) is not None:
                raise NoteExistsError(new.note_id)
            row = _new_row(new, number=1, based_on_id=None)
            await repository.add_version(session, row)
            await repository.update_passages(session, row, paragraphs)
            await _announce(session, row)
            return _to_version(row)

    async def save(self, change: Change) -> Saved:
        """Add a version. It becomes the latest, and no earlier text is lost."""
        paragraphs = paragraphs_in(change.content)
        async with self._database.transaction() as session:
            if not await repository.lock_note(session, change.note_id):
                raise NoteNotFoundError(change.note_id)
            stored = await repository.version_by_id(session, change.version_id)
            if stored is not None:
                _check_same(stored, change, based_on_id=change.based_on_id)
                return await _saved(session, stored)
            row = await _add_change(session, change)
            await repository.update_passages(session, row, paragraphs)
            await _announce(session, row)
            return await _saved(session, row)

    async def latest(self, note_id: UUID) -> Note:
        async with self._database.transaction() as session:
            row = await repository.latest_version(session, note_id)
            if row is None:
                raise NoteNotFoundError(note_id)
            version = _to_version(row)
        return Note(version=version, paragraphs=paragraphs_in(version.content))

    async def version(self, note_id: UUID, version_id: UUID) -> Version:
        """Any saved text of a note, such as one side of a conflict."""
        async with self._database.transaction() as session:
            row = await repository.version_by_id(session, version_id)
            if row is None or row.object_id != note_id:
                raise NoteNotFoundError(note_id, version_id)
            return _to_version(row)


async def _add_change(session: AsyncSession, change: Change) -> ObjectVersionRow:
    base = await repository.version_by_id(session, change.based_on_id)
    latest = await repository.latest_version(session, change.note_id)
    if base is None or base.object_id != change.note_id or latest is None:
        raise UnknownBaseError(change.based_on_id)
    row = _new_row(change, number=latest.number + 1, based_on_id=base.id)
    await repository.add_version(session, row)
    return row


async def _announce(session: AsyncSession, row: ObjectVersionRow) -> None:
    """Queue NoteSaved. It is committed with the text, or not at all."""
    saved = NoteSaved(note_id=row.object_id, version_id=row.id)
    arguments = {
        "note_id": str(saved.note_id),
        "version_id": str(saved.version_id),
    }
    await queue_job(session, Job(NOTE_SAVED_JOB, arguments))


async def _saved(session: AsyncSession, row: ObjectVersionRow) -> Saved:
    """Worked out from what is stored, so a repeated save gets the same answer."""
    before = await repository.version_by_number(session, row.object_id, row.number - 1)
    conflicts = before is not None and before.id != row.based_on_id
    return Saved(
        version=_to_version(row),
        unseen=_to_version(before) if before is not None and conflicts else None,
    )


def _check_same(
    stored: ObjectVersionRow, sent: NewNote | Change, based_on_id: UUID | None
) -> None:
    """Answering "saved" to a different text under a used ID would lose it."""
    same = (
        stored.object_id == sent.note_id
        and stored.based_on_id == based_on_id
        and stored.content == sent.content
    )
    if not same:
        raise VersionIdReusedError(sent.version_id)


def _new_row(
    sent: NewNote | Change, number: int, based_on_id: UUID | None
) -> ObjectVersionRow:
    return ObjectVersionRow(
        id=sent.version_id,
        object_id=sent.note_id,
        number=number,
        based_on_id=based_on_id,
        content=sent.content,
    )


def _to_version(row: ObjectVersionRow) -> Version:
    return Version(
        id=row.id,
        note_id=row.object_id,
        number=row.number,
        based_on_id=row.based_on_id,
        content=row.content,
        created_at=row.created_at,
    )
