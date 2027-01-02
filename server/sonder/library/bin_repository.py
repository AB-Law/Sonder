"""The database queries of the bin. Each is limited to one owner."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Job, queue_job
from sonder.library.bin_schemas import Snapshot
from sonder.library.bin_tables import BinnedNoteRow
from sonder.library.schemas import IMAGE_REMOVED_JOB


async def newest_first(session: AsyncSession, owner: AccountId) -> list[BinnedNoteRow]:
    rows = await session.scalars(
        select(BinnedNoteRow)
        .where(BinnedNoteRow.owner_id == owner)
        .order_by(BinnedNoteRow.deleted_at.desc(), BinnedNoteRow.note_id)
    )
    return list(rows)


async def locked(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> BinnedNoteRow | None:
    return await session.get(BinnedNoteRow, (owner, note_id), with_for_update=True)


async def older_than(
    session: AsyncSession, owner: AccountId, moment: datetime
) -> list[BinnedNoteRow]:
    rows = await session.scalars(
        select(BinnedNoteRow)
        .where(BinnedNoteRow.owner_id == owner, BinnedNoteRow.deleted_at < moment)
        .with_for_update(skip_locked=True)
    )
    return list(rows)


async def destroy(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """Delete a note in the bin for good. Nothing happens if it is not there."""
    row = await locked(session, owner, note_id)
    if row is not None:
        await discard(session, row)


async def discard(session: AsyncSession, row: BinnedNoteRow) -> None:
    """The row, and the files it kept."""
    snapshot = Snapshot.model_validate(row.snapshot)
    ids = [image.id for image in snapshot.images]
    ids += [file.id for file in snapshot.files]
    await queue_removal(session, row.owner_id, ids)
    await forget(session, row)


async def forget(session: AsyncSession, row: BinnedNoteRow) -> None:
    """The row only, for a note that is back."""
    await session.execute(
        delete(BinnedNoteRow).where(
            BinnedNoteRow.owner_id == row.owner_id,
            BinnedNoteRow.note_id == row.note_id,
        )
    )


async def queue_removal(
    session: AsyncSession, owner: AccountId, file_ids: list[UUID]
) -> None:
    """Queue kept files to be removed. They go after this is saved, so a failure
    here keeps them.
    """
    for file_id in file_ids:
        arguments = {"owner_id": str(owner), "image_id": str(file_id)}
        await queue_job(session, Job(IMAGE_REMOVED_JOB, arguments))
