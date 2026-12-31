"""Reads and writes a rebuild's progress. Every query is for one owner, but `all_of`."""

from collections.abc import Sequence
from datetime import timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Job, account_lock, queue_job
from sonder.extraction.rebuild_schemas import REBUILD_JOB, RebuildState, StepKey
from sonder.extraction.rebuild_tables import RebuildNoteRow, RebuildRow
from sonder.extraction.wanting import AI_PRIORITY
from sonder.notes.service import current_versions


async def locked(session: AsyncSession, owner: AccountId) -> RebuildRow | None:
    return await session.scalar(
        select(RebuildRow).where(RebuildRow.owner_id == owner).with_for_update()
    )


async def unfinished(session: AsyncSession) -> Sequence[RebuildRow]:
    """Every account's, for the worker as it starts. Locked until it commits."""
    rows = await session.scalars(
        select(RebuildRow)
        .where(RebuildRow.state != RebuildState.READY.value)
        .with_for_update()
    )
    return rows.all()


async def schedule(session: AsyncSession, row: RebuildRow, seconds: float = 0) -> None:
    """Queue the next step. Any step queued before now does nothing."""
    row.ticket += 1
    key = StepKey(owner=row.owner_id, set_id=row.set_id, ticket=row.ticket)
    arguments = {name: str(value) for name, value in key.model_dump().items()}
    delay = timedelta(seconds=seconds)
    lock = account_lock(row.owner_id)
    await queue_job(session, Job(REBUILD_JOB, arguments, delay, AI_PRIORITY, lock))


class Progress:
    """Which notes are read, and which are still to be."""

    def __init__(self, total: int, waiting: tuple[UUID, ...], failed: int) -> None:
        self.total = total
        # Not read at their newest version, oldest note first.
        self.waiting = waiting
        self.failed = failed


async def of(session: AsyncSession, owner: AccountId, set_id: UUID) -> Progress:
    versions = await current_versions(session, owner)
    rows = await session.scalars(
        select(RebuildNoteRow).where(
            RebuildNoteRow.owner_id == owner, RebuildNoteRow.set_id == set_id
        )
    )
    read = {row.note_id: row for row in rows}
    waiting = tuple(
        note_id
        for note_id, version_id in versions.items()
        if note_id not in read or read[note_id].version_id != version_id
    )
    failed = sum(row.failed for note, row in read.items() if note not in waiting)
    return Progress(len(versions), waiting, failed)


async def not_read(
    session: AsyncSession, owner: AccountId, set_id: UUID
) -> tuple[UUID, ...]:
    """Also those given up on."""
    progress = await of(session, owner, set_id)
    given_up = await session.scalars(
        select(RebuildNoteRow.note_id).where(
            RebuildNoteRow.owner_id == owner,
            RebuildNoteRow.set_id == set_id,
            RebuildNoteRow.failed,
        )
    )
    return tuple({*progress.waiting, *given_up})


async def mark(session: AsyncSession, row: RebuildNoteRow) -> None:
    added = insert(RebuildNoteRow).values(
        set_id=row.set_id,
        note_id=row.note_id,
        owner_id=row.owner_id,
        version_id=row.version_id,
        failed=row.failed,
    )
    await session.execute(
        added.on_conflict_do_update(
            index_elements=["set_id", "note_id"],
            set_={"version_id": row.version_id, "failed": row.failed},
        )
    )
