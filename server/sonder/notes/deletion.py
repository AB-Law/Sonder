"""Deletes a note for good, inside a transaction the caller opens.

Call `lock_for_deletion` first, then have other modules remove what they made
from the note, then call `delete_note`.
"""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Job, queue_job
from sonder.notes import deletion_repository, repository
from sonder.notes.schemas import NOTE_DELETED_JOB, NoteNotFoundError


async def lock_for_deletion(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> bool:
    """False if it was deleted already. Raises for a note the owner never had."""
    if await repository.lock_note(session, owner, note_id):
        return True
    if await deletion_repository.was_deleted(session, owner, note_id):
        return False
    raise NoteNotFoundError(note_id)


async def delete_note(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """Remove all the note holds, and queue NoteDeleted with it."""
    await deletion_repository.remove_rows(session, owner, note_id)
    arguments = {"owner_id": str(owner), "note_id": str(note_id)}
    await queue_job(session, Job(NOTE_DELETED_JOB, arguments))
