"""Reads and writes the link table. Every query is limited to one owner."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import ColumnElement, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.schemas import NewLink, Origin, ReviewState
from sonder.graph.tables import LinkRow


async def add_if_new(session: AsyncSession, owner: AccountId, new: NewLink) -> None:
    """Store a link you made. Does nothing if the ID is taken."""
    added = insert(LinkRow).values(
        id=new.link_id,
        owner_id=owner,
        from_id=new.from_note_id,
        to_id=new.to_note_id,
        passage_id=new.passage_id,
        kind=new.kind,
        origin=Origin.YOU,
        review_state=ReviewState.ACCEPTED,
    )
    await session.execute(added.on_conflict_do_nothing())


async def by_id(
    session: AsyncSession, owner: AccountId, link_id: UUID
) -> LinkRow | None:
    return await session.scalar(
        select(LinkRow).where(LinkRow.id == link_id, LinkRow.owner_id == owner)
    )


async def all_of(session: AsyncSession, owner: AccountId) -> Sequence[LinkRow]:
    """Every link in any review state, oldest first."""
    rows = await session.scalars(
        select(LinkRow)
        .where(LinkRow.owner_id == owner)
        .order_by(LinkRow.created_at, LinkRow.id)
    )
    return rows.all()


async def accepted_from(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> Sequence[LinkRow]:
    return await _accepted(session, owner, LinkRow.from_id == note_id)


async def accepted_to(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> Sequence[LinkRow]:
    return await _accepted(session, owner, LinkRow.to_id == note_id)


async def _accepted(
    session: AsyncSession, owner: AccountId, end: ColumnElement[bool]
) -> Sequence[LinkRow]:
    """Oldest first. Suggestions are not links until you accept them."""
    rows = await session.scalars(
        select(LinkRow)
        .where(
            end,
            LinkRow.owner_id == owner,
            LinkRow.review_state == ReviewState.ACCEPTED,
        )
        .order_by(LinkRow.created_at, LinkRow.id)
    )
    return rows.all()
