"""Deletes a note and everything made from it: all of it, or nothing."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database, Job, queue_job
from sonder.graph.service import forget_note
from sonder.library import pdf_repository, repository
from sonder.library.schemas import IMAGE_REMOVED_JOB
from sonder.notes.service import delete_note, lock_for_deletion, other_notes_holding
from sonder.spaces.service import forget_note as leave_spaces


class NoteDeletion:
    def __init__(self, database: Database) -> None:
        self._database = database

    async def delete(self, owner: AccountId, note_id: UUID) -> None:
        """There is no undo. Deleting the same note again changes nothing."""
        async with self._database.transaction() as session:
            if not await lock_for_deletion(session, owner, note_id):
                return
            await forget_note(session, owner, note_id)
            await leave_spaces(session, owner, note_id)
            await _remove_images(session, owner, note_id)
            await _remove_files(session, owner, note_id)
            await delete_note(session, owner, note_id)


async def _remove_images(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> None:
    """A picture copied into another note moves to it. The rest are removed."""
    rows = await repository.of_note(session, owner, note_id)
    holders = await other_notes_holding(
        session, owner, note_id, [row.id for row in rows]
    )
    for row in rows:
        if holder := holders.get(row.id):
            row.note_id = holder
            continue
        await session.delete(row)
        # The file goes after this is saved, so a failure here keeps the picture.
        arguments = {"owner_id": str(owner), "image_id": str(row.id)}
        await queue_job(session, Job(IMAGE_REMOVED_JOB, arguments))
    # The note cannot go while an image row still points at it.
    await session.flush()


async def _remove_files(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """The PDFs the note was made from. They are files beside the images."""
    for row in await pdf_repository.of_note(session, owner, note_id):
        await session.delete(row)
        arguments = {"owner_id": str(owner), "image_id": str(row.id)}
        await queue_job(session, Job(IMAGE_REMOVED_JOB, arguments))
    await session.flush()
