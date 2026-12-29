"""Puts a copy in its original's place in a space. Limited to one owner."""

from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.spaces.tables import SpaceMemberRow, TimelineEventRow


async def replace_member(
    session: AsyncSession,
    owner: AccountId,
    space_id: UUID,
    note_id: UUID,
    new_id: UUID,
) -> None:
    """The membership keeps all it holds, and timeline events follow it."""
    events = await session.scalars(
        select(TimelineEventRow.id).where(
            TimelineEventRow.owner_id == owner,
            TimelineEventRow.space_id == space_id,
            TimelineEventRow.note_id == note_id,
        )
    )
    named = events.all()
    in_space = (
        TimelineEventRow.owner_id == owner,
        TimelineEventRow.space_id == space_id,
        TimelineEventRow.id.in_(named),
    )
    # An event may only name a note in the space, at every step of the change.
    await session.execute(
        update(TimelineEventRow).where(*in_space).values(note_id=None)
    )
    await session.execute(
        update(SpaceMemberRow)
        .where(
            SpaceMemberRow.owner_id == owner,
            SpaceMemberRow.space_id == space_id,
            SpaceMemberRow.object_id == note_id,
        )
        .values(object_id=new_id)
    )
    await session.execute(
        update(TimelineEventRow).where(*in_space).values(note_id=new_id)
    )
