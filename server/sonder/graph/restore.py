"""Puts an export's links and map positions back, in the caller's transaction."""

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.schemas import GraphArchive
from sonder.graph.tables import LinkRow, MapPositionRow


async def restore_graph_archive(
    session: AsyncSession, owner: AccountId, archive: GraphArchive
) -> None:
    """Restore the notes first: every link and map belongs to one of them."""
    session.add_all(
        LinkRow(
            id=link.id,
            owner_id=owner,
            from_id=link.from_note_id,
            to_id=link.to_note_id,
            passage_id=link.passage_id,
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
