"""Reads everything the graph keeps for one owner, for an export."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph import (
    decisions,
    found_repository,
    map_repository,
    reason_service,
    repository,
)
from sonder.graph.archive_schemas import (
    ArchivedEntity,
    ArchivedLink,
    ArchivedMention,
    ArchivedSuggestion,
    GraphArchive,
)
from sonder.graph.connection_archive import read_connections
from sonder.graph.contradiction_archive import read_contradictions
from sonder.graph.found_schemas import Decision, FoundKind
from sonder.graph.schemas import MapPosition
from sonder.graph.stated_view_archive import read_views
from sonder.graph.suggestion_schemas import SuggestionState
from sonder.graph.suggestion_tables import SuggestionRow
from sonder.graph.views import to_link


async def read_graph_archive(session: AsyncSession, owner: AccountId) -> GraphArchive:
    """Give it a snapshot session, so it agrees with the notes read with it."""
    links = await repository.all_of(session, owner)
    boxes = await map_repository.all_of(session, owner)
    entities = await found_repository.all_entities(session, owner)
    mentions = await found_repository.all_mentions(session, owner)
    suggestions = await session.scalars(
        select(SuggestionRow)
        .where(SuggestionRow.owner_id == owner)
        .order_by(SuggestionRow.created_at, SuggestionRow.id)
    )
    return GraphArchive(
        connections=await read_connections(session, owner),
        views=await read_views(session, owner),
        contradictions=await read_contradictions(session, owner),
        links=tuple(
            ArchivedLink(
                **to_link(row).model_dump(),
                reason=row.reason,
                quote=row.quote,
                to_quote=row.to_quote,
                to_passage_id=row.to_passage_id,
            )
            for row in links
        ),
        map_positions=tuple(
            MapPosition(map_note_id=b.map_note_id, note_id=b.note_id, x=b.x, y=b.y)
            for b in boxes
        ),
        entities=tuple(
            ArchivedEntity(
                id=e.id,
                kind=FoundKind(e.kind),
                name=e.name,
                world_id=e.world_id,
                split_from=e.split_from,
                created_at=e.created_at,
                merged_into=e.merged_into,
                merged_at=e.merged_at,
            )
            for e in entities
        ),
        mentions=tuple(
            ArchivedMention(
                id=m.id,
                entity_id=m.entity_id,
                note_id=m.note_id,
                passage_id=m.passage_id,
                quote=m.quote,
                created_at=m.created_at,
            )
            for m in mentions
        ),
        suggestions=tuple(
            ArchivedSuggestion(
                id=s.id,
                note_id=s.note_id,
                passage_id=s.passage_id,
                kind=FoundKind(s.kind),
                name=s.name,
                quote=s.quote,
                target_note_id=s.target_note_id,
                target_entity_id=s.target_entity_id,
                state=SuggestionState(s.state),
                merged_entity_id=s.merged_entity_id,
                created_at=s.created_at,
                decided_at=s.decided_at,
                reason=reason_service.stored(s),
            )
            for s in suggestions
        ),
    )


async def read_decisions(
    session: AsyncSession, owner: AccountId
) -> tuple[Decision, ...]:
    rows = await decisions.all_of(session, owner)
    return tuple(decisions.to_decision(row) for row in rows)
