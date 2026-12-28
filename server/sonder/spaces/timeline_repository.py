"""Reads and writes timeline events, in the caller's transaction.

Every query is limited to one owner.
"""

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.spaces.tables import TimelineEventRow
from sonder.spaces.timeline_schemas import Placement, Side, StoredEvent


def to_event(row: TimelineEventRow) -> StoredEvent:
    placement = None
    if row.anchor_id is not None and row.side is not None:
        placement = Placement(
            side=Side(row.side), anchor_id=row.anchor_id, words=row.words
        )
    return StoredEvent(
        id=row.id,
        name=row.name,
        date=row.date,
        placement=placement,
        note_id=row.note_id,
        created_at=row.created_at,
    )


def new_row(owner: AccountId, space_id: UUID, event: StoredEvent) -> TimelineEventRow:
    place = event.placement
    return TimelineEventRow(
        space_id=space_id,
        id=event.id,
        owner_id=owner,
        name=event.name,
        date=event.date,
        side=None if place is None else place.side.value,
        anchor_id=None if place is None else place.anchor_id,
        words=None if place is None else place.words,
        note_id=event.note_id,
        created_at=event.created_at,
    )


async def events(
    session: AsyncSession, owner: AccountId, space_id: UUID
) -> list[StoredEvent]:
    """Oldest first."""
    rows = await session.scalars(
        select(TimelineEventRow)
        .where(
            TimelineEventRow.owner_id == owner, TimelineEventRow.space_id == space_id
        )
        .order_by(TimelineEventRow.created_at, TimelineEventRow.id)
    )
    return [to_event(row) for row in rows]


async def save_event(
    session: AsyncSession, owner: AccountId, space_id: UUID, event: StoredEvent
) -> None:
    """Adds it, or replaces the one with its ID."""
    await session.merge(new_row(owner, space_id, event))
    await session.flush()


async def remove_event(
    session: AsyncSession, owner: AccountId, space_id: UUID, event_id: UUID
) -> None:
    await session.execute(
        delete(TimelineEventRow).where(
            TimelineEventRow.owner_id == owner,
            TimelineEventRow.space_id == space_id,
            TimelineEventRow.id == event_id,
        )
    )
