"""Reads everything the graph keeps for one owner, for an export."""

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph import decisions, found_repository, map_repository, repository
from sonder.graph.archive_schemas import (
    ArchivedEntity,
    ArchivedMention,
    GraphArchive,
)
from sonder.graph.found_schemas import Decision, FoundKind
from sonder.graph.schemas import MapPosition
from sonder.graph.views import to_link


async def read_graph_archive(session: AsyncSession, owner: AccountId) -> GraphArchive:
    """Give it a snapshot session, so it agrees with the notes read with it."""
    links = await repository.all_of(session, owner)
    boxes = await map_repository.all_of(session, owner)
    entities = await found_repository.all_entities(session, owner)
    mentions = await found_repository.all_mentions(session, owner)
    return GraphArchive(
        links=tuple(to_link(row) for row in links),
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
    )


async def read_decisions(
    session: AsyncSession, owner: AccountId
) -> tuple[Decision, ...]:
    rows = await decisions.all_of(session, owner)
    return tuple(decisions.to_decision(row) for row in rows)
