"""The public side of the notes module."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database, Job, queue_job
from sonder.notes import repository
from sonder.notes.group_schemas import (
    Group,
    GroupedNote,
    GroupExistsError,
    GroupKind,
    GroupNotFoundError,
    NewGroup,
)
from sonder.notes.group_service import NoteGroups
from sonder.notes.paragraphs import paragraphs_in
from sonder.notes.references import NoteReferences, ParagraphKey
from sonder.notes.schemas import (
    NOTE_SAVED_JOB,
    Change,
    Content,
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
from sonder.notes.text_search import NoteTextSearch, TextMatch, TextQuery
from sonder.notes.type_schemas import (
    FieldDefinition,
    FieldExistsError,
    FieldKind,
    FieldValue,
    InvalidValueError,
    NewNoteType,
    NoteProperties,
    NoteType,
    NoteTypeExistsError,
    NoteTypeNotFoundError,
    TypeChoice,
    UnknownFieldError,
    ValueChanges,
)
from sonder.notes.type_service import NoteTypes

__all__ = [
    "NOTE_SAVED_JOB",
    "Change",
    "Content",
    "FieldDefinition",
    "FieldExistsError",
    "FieldKind",
    "FieldValue",
    "Group",
    "GroupExistsError",
    "GroupKind",
    "GroupNotFoundError",
    "GroupedNote",
    "InvalidContentError",
    "InvalidValueError",
    "NewGroup",
    "NewNote",
    "NewNoteType",
    "Note",
    "NoteError",
    "NoteExistsError",
    "NoteGroups",
    "NoteNotFoundError",
    "NoteProperties",
    "NoteReferences",
    "NoteSaved",
    "NoteTextSearch",
    "NoteType",
    "NoteTypeExistsError",
    "NoteTypeNotFoundError",
    "NoteTypes",
    "Notes",
    "Paragraph",
    "ParagraphKey",
    "Saved",
    "TextMatch",
    "TextQuery",
    "TypeChoice",
    "UnknownBaseError",
    "UnknownFieldError",
    "ValueChanges",
    "Version",
    "VersionIdReusedError",
]


class Notes:
    """Creates, saves and reads notes.

    Every method takes the owner, and sees only that account's notes.
    """

    def __init__(self, database: Database) -> None:
        self._database = database

    async def create(self, owner: AccountId, new: NewNote) -> Version:
        """Store a new note. Sending the same one again changes nothing."""
        paragraphs = paragraphs_in(new.content)
        async with self._database.transaction() as session:
            await repository.add_note_if_new(session, owner, new.note_id)
            if not await repository.lock_note(session, owner, new.note_id):
                raise NoteExistsError(new.note_id)
            stored = await repository.version_by_id(session, owner, new.version_id)
            if stored is not None:
                _check_same(stored, new, based_on_id=None)
                return _to_version(stored)
            if await repository.latest_version(session, owner, new.note_id):
                raise NoteExistsError(new.note_id)
            row = _new_row(new, number=1, based_on_id=None)
            await _add_version(session, row)
            await repository.update_passages(session, owner, row, paragraphs)
            await _announce(session, owner, row)
            return _to_version(row)

    async def save(self, owner: AccountId, change: Change) -> Saved:
        """Add a version. It becomes the latest, and no earlier text is lost."""
        paragraphs = paragraphs_in(change.content)
        async with self._database.transaction() as session:
            if not await repository.lock_note(session, owner, change.note_id):
                raise NoteNotFoundError(change.note_id)
            stored = await repository.version_by_id(session, owner, change.version_id)
            if stored is not None:
                _check_same(stored, change, based_on_id=change.based_on_id)
                return await _saved(session, owner, stored)
            row = await _add_change(session, owner, change)
            await repository.update_passages(session, owner, row, paragraphs)
            await _announce(session, owner, row)
            return await _saved(session, owner, row)

    async def latest(self, owner: AccountId, note_id: UUID) -> Note:
        async with self._database.transaction() as session:
            row = await repository.latest_version(session, owner, note_id)
            if row is None:
                raise NoteNotFoundError(note_id)
            version = _to_version(row)
        return Note(version=version, paragraphs=paragraphs_in(version.content))

    async def version(
        self, owner: AccountId, note_id: UUID, version_id: UUID
    ) -> Version:
        """Any saved text of a note, such as one side of a conflict."""
        async with self._database.transaction() as session:
            row = await repository.version_by_id(session, owner, version_id)
            if row is None or row.object_id != note_id:
                raise NoteNotFoundError(note_id, version_id)
            return _to_version(row)


async def _add_version(session: AsyncSession, row: ObjectVersionRow) -> None:
    # The owner's own versions were checked already, so this is someone else's.
    if await repository.version_id_is_used(session, row.id):
        raise VersionIdReusedError(row.id)
    await repository.add_version(session, row)


async def _add_change(
    session: AsyncSession, owner: AccountId, change: Change
) -> ObjectVersionRow:
    base = await repository.version_by_id(session, owner, change.based_on_id)
    latest = await repository.latest_version(session, owner, change.note_id)
    if base is None or base.object_id != change.note_id or latest is None:
        raise UnknownBaseError(change.based_on_id)
    row = _new_row(change, number=latest.number + 1, based_on_id=base.id)
    await _add_version(session, row)
    return row


async def _announce(
    session: AsyncSession, owner: AccountId, row: ObjectVersionRow
) -> None:
    """Queue NoteSaved. It is committed with the text, or not at all."""
    saved = NoteSaved(owner_id=owner, note_id=row.object_id, version_id=row.id)
    arguments = {
        "owner_id": str(saved.owner_id),
        "note_id": str(saved.note_id),
        "version_id": str(saved.version_id),
    }
    await queue_job(session, Job(NOTE_SAVED_JOB, arguments))


async def _saved(
    session: AsyncSession, owner: AccountId, row: ObjectVersionRow
) -> Saved:
    """Worked out from what is stored, so a repeated save gets the same answer."""
    before = await repository.version_by_number(
        session, owner, row.object_id, row.number - 1
    )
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
