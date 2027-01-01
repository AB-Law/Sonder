"""Reads the schedule for an export, and puts one back."""

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.schedule import repository
from sonder.schedule.schemas import ArchivedEntry
from sonder.schedule.tables import ScheduleEntryRow


async def read_schedule_archive(
    session: AsyncSession, owner: AccountId
) -> tuple[ArchivedEntry, ...]:
    rows = await repository.every(session, owner)
    return tuple(
        ArchivedEntry(
            id=row.id,
            day=row.day,
            starts=row.starts,
            ends=row.ends,
            title=row.title,
            created_at=row.created_at,
        )
        for row in rows
    )


async def holds_schedule(session: AsyncSession, owner: AccountId) -> bool:
    return await repository.any_entry(session, owner)


async def restore_schedule_archive(
    session: AsyncSession, owner: AccountId, entries: tuple[ArchivedEntry, ...]
) -> None:
    """Every row gets the given owner, whoever the export came from."""
    session.add_all(
        ScheduleEntryRow(
            id=entry.id,
            owner_id=owner,
            day=entry.day,
            starts=entry.starts,
            ends=entry.ends,
            title=entry.title,
            created_at=entry.created_at,
        )
        for entry in entries
    )
    await session.flush()
