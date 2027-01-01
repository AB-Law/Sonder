"""Reads and writes `daily_page`. Every query is limited to one owner."""

from datetime import date
from uuid import UUID

from sqlalchemy import exists, func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.daily_tables import DailyPageRow
from sonder.notes.tables import PassageRow


async def lock_day(session: AsyncSession, owner: AccountId, day: date) -> None:
    """Make other requests for this page wait until this transaction ends."""
    await session.execute(select(func.pg_advisory_xact_lock(owner, day.toordinal())))


async def note_of(session: AsyncSession, owner: AccountId, day: date) -> UUID | None:
    return await session.scalar(
        select(DailyPageRow.note_id).where(
            DailyPageRow.owner_id == owner, DailyPageRow.day == day
        )
    )


def add(session: AsyncSession, owner: AccountId, day: date, note_id: UUID) -> None:
    session.add(DailyPageRow(owner_id=owner, day=day, note_id=note_id))


async def days_with_words(
    session: AsyncSession, owner: AccountId, first: date, last: date
) -> tuple[date, ...]:
    """The days from first to last whose page has any words, oldest first."""
    days = await session.scalars(
        select(DailyPageRow.day)
        .join(PassageRow, PassageRow.object_id == DailyPageRow.note_id)
        .where(
            DailyPageRow.owner_id == owner,
            DailyPageRow.day.between(first, last),
            PassageRow.position.is_not(None),
            PassageRow.text.regexp_match(r"\S"),
        )
        .distinct()
        .order_by(DailyPageRow.day)
    )
    return tuple(days)


async def first_lines(
    session: AsyncSession, owner: AccountId, first: date, last: date, length: int
) -> tuple[tuple[date, str], ...]:
    """The first paragraph with words of each written day, cut to the length."""
    rows = await session.execute(
        select(DailyPageRow.day, func.left(PassageRow.text, length))
        .join(PassageRow, PassageRow.object_id == DailyPageRow.note_id)
        .where(
            DailyPageRow.owner_id == owner,
            DailyPageRow.day.between(first, last),
            PassageRow.position.is_not(None),
            PassageRow.text.regexp_match(r"\S"),
        )
        .ext(distinct_on(DailyPageRow.day))
        .order_by(DailyPageRow.day, PassageRow.position)
    )
    return tuple((day, line) for day, line in rows)


async def blank_pages(session: AsyncSession, owner: AccountId) -> frozenset[UUID]:
    """The pages with no words."""
    words = exists().where(
        PassageRow.object_id == DailyPageRow.note_id,
        PassageRow.position.is_not(None),
        PassageRow.text.regexp_match(r"\S"),
    )
    found = await session.scalars(
        select(DailyPageRow.note_id).where(DailyPageRow.owner_id == owner, ~words)
    )
    return frozenset(found)


async def days_of(
    session: AsyncSession, owner: AccountId, note_ids: frozenset[UUID]
) -> dict[UUID, date]:
    """The day of each of these notes that is a journal page."""
    found = await session.execute(
        select(DailyPageRow.note_id, DailyPageRow.day).where(
            DailyPageRow.owner_id == owner, DailyPageRow.note_id.in_(note_ids)
        )
    )
    return {note_id: day for note_id, day in found}


async def journal_notes(
    session: AsyncSession, owner: AccountId, note_ids: frozenset[UUID]
) -> frozenset[UUID]:
    found = await session.scalars(
        select(DailyPageRow.note_id).where(
            DailyPageRow.owner_id == owner, DailyPageRow.note_id.in_(note_ids)
        )
    )
    return frozenset(found)
