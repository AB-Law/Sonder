"""Reads and writes the map_position table. Every query is limited to one owner."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.schemas import BoxPosition
from sonder.graph.tables import MapPositionRow


async def put(
    session: AsyncSession, owner: AccountId, map_note_id: UUID, box: BoxPosition
) -> None:
    """Store where a box is, replacing where it was."""
    added = insert(MapPositionRow).values(
        owner_id=owner,
        map_note_id=map_note_id,
        note_id=box.note_id,
        x=box.x,
        y=box.y,
    )
    await session.execute(
        added.on_conflict_do_update(
            index_elements=[MapPositionRow.map_note_id, MapPositionRow.note_id],
            set_={"x": box.x, "y": box.y},
            where=MapPositionRow.owner_id == owner,
        )
    )


async def on_map(
    session: AsyncSession, owner: AccountId, map_note_id: UUID
) -> Sequence[MapPositionRow]:
    rows = await session.scalars(
        select(MapPositionRow)
        .where(
            MapPositionRow.owner_id == owner,
            MapPositionRow.map_note_id == map_note_id,
        )
        .order_by(MapPositionRow.note_id)
    )
    return rows.all()


async def all_of(session: AsyncSession, owner: AccountId) -> Sequence[MapPositionRow]:
    rows = await session.scalars(
        select(MapPositionRow)
        .where(MapPositionRow.owner_id == owner)
        .order_by(MapPositionRow.map_note_id, MapPositionRow.note_id)
    )
    return rows.all()
