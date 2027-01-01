"""Reads and writes `schedule_entry`. Every query is limited to one owner."""

from datetime import date
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.schedule.schemas import EntryDetails
from sonder.schedule.tables import ScheduleEntryRow


async def between(
    session: AsyncSession, owner: AccountId, first: date, last: date
) -> list[ScheduleEntryRow]:
    """By day, then all-day entries, then by start."""
    rows = await session.scalars(
        select(ScheduleEntryRow)
        .where(
            ScheduleEntryRow.owner_id == owner,
            ScheduleEntryRow.day.between(first, last),
        )
        .order_by(
            ScheduleEntryRow.day,
            ScheduleEntryRow.starts.nulls_first(),
            ScheduleEntryRow.created_at,
            ScheduleEntryRow.id,
        )
    )
    return list(rows)


async def every(session: AsyncSession, owner: AccountId) -> list[ScheduleEntryRow]:
    rows = await session.scalars(
        select(ScheduleEntryRow)
        .where(ScheduleEntryRow.owner_id == owner)
        .order_by(ScheduleEntryRow.day, ScheduleEntryRow.id)
    )
    return list(rows)


async def any_entry(session: AsyncSession, owner: AccountId) -> bool:
    query = select(ScheduleEntryRow.id).where(ScheduleEntryRow.owner_id == owner)
    return await session.scalar(query.limit(1)) is not None


async def put(
    session: AsyncSession, owner: AccountId, entry_id: UUID, details: EntryDetails
) -> bool:
    """Adds or changes the entry. False if the ID is another account's."""
    new = insert(ScheduleEntryRow).values(
        id=entry_id,
        owner_id=owner,
        day=details.day,
        starts=details.starts,
        ends=details.ends,
        title=details.title,
    )
    change = new.on_conflict_do_update(
        index_elements=[ScheduleEntryRow.id],
        set_={
            "day": new.excluded.day,
            "starts": new.excluded.starts,
            "ends": new.excluded.ends,
            "title": new.excluded.title,
        },
        where=ScheduleEntryRow.owner_id == owner,
    ).returning(ScheduleEntryRow.id)
    return await session.scalar(change) is not None


async def remove(session: AsyncSession, owner: AccountId, entry_id: UUID) -> bool:
    gone = delete(ScheduleEntryRow).where(
        ScheduleEntryRow.owner_id == owner, ScheduleEntryRow.id == entry_id
    )
    return await session.scalar(gone.returning(ScheduleEntryRow.id)) is not None
