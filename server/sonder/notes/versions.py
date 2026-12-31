"""The steps that store a new version, inside a transaction the caller opens."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Job, queue_job
from sonder.notes import deletion_repository, repository
from sonder.notes.paragraphs import paragraphs_in
from sonder.notes.schemas import (
    NOTE_SAVED_JOB,
    Change,
    NewNote,
    NoteExistsError,
    NoteNotFoundError,
    NoteSaved,
    Version,
    VersionIdReusedError,
)
from sonder.notes.tables import ObjectVersionRow


async def create_in(session: AsyncSession, owner: AccountId, new: NewNote) -> Version:
    """Store a new note and its first version. A repeat changes nothing."""
    paragraphs = paragraphs_in(new.content)
    await repository.add_note_if_new(session, owner, new.note_id)
    if not await repository.lock_note(session, owner, new.note_id):
        raise NoteExistsError(new.note_id)
    # After the lock, which waits for a deletion that is under way.
    if await deletion_repository.was_deleted(session, owner, new.note_id):
        raise NoteNotFoundError(new.note_id)
    stored = await repository.version_by_id(session, owner, new.version_id)
    if stored is not None:
        check_same(stored, new, based_on_id=None)
        return to_version(stored)
    if await repository.latest_version(session, owner, new.note_id):
        raise NoteExistsError(new.note_id)
    row = new_row(new, number=1, based_on_id=None)
    await add_version(session, row)
    await repository.update_passages(session, owner, row, paragraphs)
    await announce(session, owner, row)
    return to_version(row)


async def add_version(session: AsyncSession, row: ObjectVersionRow) -> None:
    # The owner's own versions were checked already, so this is someone else's.
    if await repository.version_id_is_used(session, row.id):
        raise VersionIdReusedError(row.id)
    await repository.add_version(session, row)


async def announce(
    session: AsyncSession, owner: AccountId, row: ObjectVersionRow
) -> None:
    """Queue NoteSaved. It is committed with the text, or not at all."""
    saved = NoteSaved(owner_id=owner, note_id=row.object_id, version_id=row.id)
    arguments = {
        "owner_id": str(saved.owner_id),
        "note_id": str(saved.note_id),
        "version_id": str(saved.version_id),
    }
    # One at a time for each account, so two saves cannot line up the same work.
    await queue_job(session, Job(NOTE_SAVED_JOB, arguments, lock=f"notes:{owner}"))


def check_same(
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


def new_row(
    sent: NewNote | Change, number: int, based_on_id: UUID | None
) -> ObjectVersionRow:
    return ObjectVersionRow(
        id=sent.version_id,
        object_id=sent.note_id,
        number=number,
        based_on_id=based_on_id,
        content=sent.content,
    )


def to_version(row: ObjectVersionRow) -> Version:
    return Version(
        id=row.id,
        note_id=row.object_id,
        number=row.number,
        based_on_id=row.based_on_id,
        content=row.content,
        created_at=row.created_at,
    )
