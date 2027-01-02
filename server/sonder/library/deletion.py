"""Deletes a note and everything made from it: all of it, or nothing."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph.service import forget_note
from sonder.library import bin_repository, pdf_repository, repository
from sonder.library.bin_schemas import KeptFile, KeptImage
from sonder.notes.service import delete_note, lock_for_deletion, other_notes_holding
from sonder.spaces.service import forget_note as leave_spaces


class NoteDeletion:
    def __init__(self, database: Database) -> None:
        self._database = database

    async def delete(self, owner: AccountId, note_id: UUID) -> None:
        """For good: there is no undo. Also a note that is in the bin."""
        async with self._database.transaction() as session:
            if not await lock_for_deletion(session, owner, note_id):
                await bin_repository.destroy(session, owner, note_id)
                return
            images, files = await remove_note(session, owner, note_id)
            kept = [image.id for image in images] + [file.id for file in files]
            await bin_repository.queue_removal(session, owner, kept)


async def remove_note(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> tuple[tuple[KeptImage, ...], tuple[KeptFile, ...]]:
    """Removes the note's rows, and says which pictures and PDFs were its own.

    The caller has locked the note. Their files are still there: the caller
    removes them, or keeps them for the bin.
    """
    await forget_note(session, owner, note_id)
    await leave_spaces(session, owner, note_id)
    images = await _remove_images(session, owner, note_id)
    files = await _remove_files(session, owner, note_id)
    await delete_note(session, owner, note_id)
    return images, files


async def _remove_images(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> tuple[KeptImage, ...]:
    """A picture copied into another note moves to it. The rest are removed."""
    rows = await repository.of_note(session, owner, note_id)
    holders = await other_notes_holding(
        session, owner, note_id, [row.id for row in rows]
    )
    removed: list[KeptImage] = []
    for row in rows:
        if holder := holders.get(row.id):
            row.note_id = holder
            continue
        removed.append(
            KeptImage(
                id=row.id,
                content_type=row.content_type,
                sha256=row.sha256,
                created_at=row.created_at,
            )
        )
        await session.delete(row)
    # The note cannot go while an image row still points at it.
    await session.flush()
    return tuple(removed)


async def _remove_files(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> tuple[KeptFile, ...]:
    """The PDFs the note was made from. They are files beside the images."""
    removed: list[KeptFile] = []
    for row in await pdf_repository.of_note(session, owner, note_id):
        removed.append(
            KeptFile(
                id=row.id,
                name=row.name,
                sha256=row.sha256,
                created_at=row.created_at,
            )
        )
        await session.delete(row)
    await session.flush()
    return tuple(removed)
