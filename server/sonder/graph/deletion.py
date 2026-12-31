"""Removes what the graph holds about a note that is being deleted."""

from uuid import UUID

from sqlalchemy import delete, or_
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph import (
    connection_repository,
    contradiction_repository,
    decisions,
    found_repository,
    reason_service,
    stated_view_repository,
)
from sonder.graph.result_sets import in_every_set
from sonder.graph.suggestion_tables import SuggestionRow
from sonder.graph.tables import LinkRow, MapPositionRow


async def forget_note(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """Links from and to the note, its own map, its box on other maps, what AI
    found in it and your choices about it. In both sets of AI results.
    """
    with in_every_set():
        await _forget(session, owner, note_id)


async def _forget(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    await session.execute(
        delete(SuggestionRow).where(
            SuggestionRow.owner_id == owner,
            or_(
                SuggestionRow.note_id == note_id,
                SuggestionRow.target_note_id == note_id,
            ),
        )
    )
    await reason_service.forget_from(session, owner, note_id)
    await found_repository.forget(session, owner, note_id)
    await decisions.forget(session, owner, note_id)
    await connection_repository.forget(session, owner, note_id)
    await stated_view_repository.forget(session, owner, note_id)
    await contradiction_repository.forget(session, owner, note_id)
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
