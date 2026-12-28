"""Reads and writes `ai_job`. Every query is limited to one owner, but `waiting`."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.extraction.schemas import FailedJob, JobKey, Status
from sonder.extraction.tables import AiJobRow


async def lock_job(
    session: AsyncSession, owner: AccountId, note_id: UUID, task: str
) -> AiJobRow | None:
    return await session.scalar(
        select(AiJobRow)
        .where(
            AiJobRow.owner_id == owner,
            AiJobRow.note_id == note_id,
            AiJobRow.task == task,
        )
        .with_for_update()
    )


async def waiting(session: AsyncSession) -> tuple[AiJobRow, ...]:
    """Every account's, for the worker as it starts. Locked until it commits."""
    found = await session.scalars(
        select(AiJobRow)
        .where(AiJobRow.status == Status.WAITING.value)
        .order_by(AiJobRow.updated_at)
        .with_for_update()
    )
    return tuple(found)


async def failed(session: AsyncSession, owner: AccountId) -> tuple[FailedJob, ...]:
    """Oldest first."""
    rows = await session.scalars(
        select(AiJobRow)
        .where(AiJobRow.owner_id == owner, AiJobRow.status == Status.FAILED.value)
        .order_by(AiJobRow.updated_at, AiJobRow.note_id, AiJobRow.task)
    )
    return tuple(
        FailedJob(
            note_id=row.note_id,
            task=row.task,
            failure=row.failure or "",
            failed_at=row.updated_at,
        )
        for row in rows
    )


def key_of(row: AiJobRow) -> JobKey:
    return JobKey(
        owner=row.owner_id, note_id=row.note_id, task=row.task, ticket=row.ticket
    )
