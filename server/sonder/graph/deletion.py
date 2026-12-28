"""Removes what the graph holds about a note that is being deleted."""

from uuid import UUID

from sqlalchemy import delete, or_
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.tables import LinkRow, MapPositionRow


async def forget_note(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """Links from and to the note, its own map, and its box on other maps."""
    await session.execute(
        delete(LinkRow).where(
            LinkRow.owner_id == owner,
            or_(LinkRow.from_id == note_id, LinkRow.to_id == note_id),
        )
    )
    await session.execute(
        delete(MapPositionRow).where(
            MapPositionRow.owner_id == owner,
            or_(
                MapPositionRow.map_note_id == note_id,
                MapPositionRow.note_id == note_id,
            ),
        )
    )
