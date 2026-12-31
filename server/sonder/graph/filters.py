"""What a graph is narrowed to, for every graph view. See near.md.

Narrowing happens before a page of 500 is chosen, so a match is never lost
beyond it: first the links with `links_by`, then the notes with `wanted_notes`.
"""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.near_walk import Edge
from sonder.graph.schemas import Frozen, Origin
from sonder.notes.match_service import KindWanted, notes_of

__all__ = ["GraphFilter", "links_by", "wanted_notes"]


class GraphFilter(Frozen):
    """Null is "all"."""

    type: KindWanted | None = None
    # A tag's ID.
    tag: UUID | None = None
    # Whose links: yours or AI's.
    by: Origin | None = None


def links_by(edges: Collection[Edge], filters: GraphFilter) -> list[Edge]:
    """The links that are followed and drawn."""
    if filters.by is None:
        return list(edges)
    yours = filters.by is Origin.YOU
    return [edge for edge in edges if edge.yours == yours]


async def wanted_notes(
    session: AsyncSession, owner: AccountId, filters: GraphFilter
) -> frozenset[str] | None:
    """The notes that may be shown, or None for any."""
    if filters.type is None and filters.tag is None:
        return None
    return await notes_of(session, owner, filters.type, filters.tag)
