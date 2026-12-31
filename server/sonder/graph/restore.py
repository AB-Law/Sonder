"""Puts back what an export holds of the graph, in the caller's transaction."""

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph import reason_service
from sonder.graph.archive_schemas import GraphArchive
from sonder.graph.connection_archive import restore_connections
from sonder.graph.contradiction_archive import restore_contradictions
from sonder.graph.found_schemas import Decision
from sonder.graph.found_tables import DecisionRow, EntityRow, MentionRow
from sonder.graph.stated_view_archive import restore_views
from sonder.graph.suggestion_tables import SuggestionRow
from sonder.graph.tables import LinkRow, MapPositionRow


async def restore_graph_archive(
    session: AsyncSession,
    owner: AccountId,
    archive: GraphArchive,
    decisions: tuple[Decision, ...] = (),
) -> None:
    """Restore the notes first: everything here belongs to one of them."""
    await _restore_found(session, owner, archive)
    restore_connections(session, owner, archive.connections)
    restore_views(session, owner, archive.views)
    restore_contradictions(session, owner, archive.contradictions)
    session.add_all(
        DecisionRow(
            id=choice.id,
            owner_id=owner,
            note_id=choice.note_id,
            other_note_id=choice.other_note_id,
            kind=None if choice.kind is None else choice.kind.value,
            name=choice.name,
            created_at=choice.created_at,
        )
        for choice in decisions
    )
    session.add_all(
        LinkRow(
            id=link.id,
            owner_id=owner,
            from_id=link.from_note_id,
            to_id=link.to_note_id,
            passage_id=link.passage_id,
            reason=link.reason,
            quote=link.quote,
            to_quote=link.to_quote,
            to_passage_id=link.to_passage_id,
            kind=link.kind.value,
            origin=link.origin.value,
            review_state=link.review_state.value,
            created_at=link.created_at,
        )
        for link in archive.links
    )
    session.add_all(
        MapPositionRow(
            map_note_id=box.map_note_id,
            note_id=box.note_id,
            owner_id=owner,
            x=box.x,
            y=box.y,
        )
        for box in archive.map_positions
    )
    await session.flush()


async def _restore_found(
    session: AsyncSession, owner: AccountId, archive: GraphArchive
) -> None:
    session.add_all(
        EntityRow(
            id=item.id,
            owner_id=owner,
            kind=item.kind.value,
            name=item.name,
            world_id=item.world_id,
            split_from=item.split_from,
            created_at=item.created_at,
        )
        for item in archive.entities
    )
    await session.flush()
    session.add_all(
        MentionRow(
            id=mention.id,
            owner_id=owner,
            entity_id=mention.entity_id,
            note_id=mention.note_id,
            passage_id=mention.passage_id,
            quote=mention.quote,
            created_at=mention.created_at,
        )
        for mention in archive.mentions
    )
    await session.flush()
    await _restore_merges(session, owner, archive)


async def _restore_merges(
    session: AsyncSession, owner: AccountId, archive: GraphArchive
) -> None:
    """After every item is there, as one can point at a later one."""
    for item in archive.entities:
        if item.merged_into is None:
            continue
        await session.execute(
            update(EntityRow)
            .where(EntityRow.owner_id == owner, EntityRow.id == item.id)
            .values(merged_into=item.merged_into, merged_at=item.merged_at)
        )
    for x in archive.suggestions:
        row = SuggestionRow(
            id=x.id,
            owner_id=owner,
            note_id=x.note_id,
            passage_id=x.passage_id,
            kind=x.kind.value,
            name=x.name,
            quote=x.quote,
            target_note_id=x.target_note_id,
            target_entity_id=x.target_entity_id,
            state=x.state.value,
            merged_entity_id=x.merged_entity_id,
            created_at=x.created_at,
            decided_at=x.decided_at,
        )
        reason_service.put(row, x.reason)
        session.add(row)
