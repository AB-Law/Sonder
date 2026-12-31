"""Reads the links for a note's graph. Every query is limited to one owner."""

from collections.abc import Collection, Sequence
from uuid import UUID

from sqlalchemy import String, cast, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.near_walk import Edge
from sonder.graph.schemas import Origin, ReviewState
from sonder.graph.tables import LinkRow


async def accepted_edges(session: AsyncSession, owner: AccountId) -> list[Edge]:
    """Only the columns the walk needs: whole rows are too slow at this size."""
    rows = await session.execute(
        select(
            cast(LinkRow.id, String),
            cast(LinkRow.from_id, String),
            cast(LinkRow.to_id, String),
            LinkRow.origin,
        ).where(LinkRow.owner_id == owner, LinkRow.review_state == ReviewState.ACCEPTED)
    )
    return [
        Edge(link_id, from_id, to_id, origin == Origin.YOU)
        for link_id, from_id, to_id, origin in rows
    ]


async def by_ids(
    session: AsyncSession, owner: AccountId, link_ids: Collection[UUID]
) -> Sequence[LinkRow]:
    """Oldest first."""
    rows = await session.scalars(
        select(LinkRow)
        .where(LinkRow.owner_id == owner, LinkRow.id.in_(link_ids))
        .order_by(LinkRow.created_at, LinkRow.id)
    )
    return rows.all()
