"""Reads and writes found items and their mentions, each for one owner."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, exists, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from sonder.accounts.service import AccountId
from sonder.graph.found_tables import EntityRow, MentionRow
from sonder.graph.schemas import Origin
from sonder.graph.tables import LinkRow


async def mentions_in(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> Sequence[tuple[MentionRow, EntityRow]]:
    """Each mention in the note with its item, oldest first."""
    rows = await session.execute(
        select(MentionRow, EntityRow)
        .join(EntityRow, EntityRow.id == MentionRow.entity_id)
        .where(MentionRow.owner_id == owner, MentionRow.note_id == note_id)
        .order_by(MentionRow.created_at, MentionRow.id)
    )
    return [(mention, entity) for mention, entity in rows]


async def entity(
    session: AsyncSession, owner: AccountId, entity_id: UUID
) -> EntityRow | None:
    return await session.scalar(
        select(EntityRow).where(EntityRow.id == entity_id, EntityRow.owner_id == owner)
    )


async def drop_unmentioned(session: AsyncSession, owner: AccountId) -> None:
    """An item that no note mentions is gone, and its name with it.

    One with another merged into it stays while that one is mentioned.
    """
    part = aliased(EntityRow)
    unused = (
        delete(EntityRow)
        .where(
            EntityRow.owner_id == owner,
            ~exists().where(MentionRow.entity_id == EntityRow.id),
            ~exists().where(part.merged_into == EntityRow.id),
        )
        .returning(EntityRow.id)
    )
    while (await session.scalars(unused)).all():
        pass


async def forget(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    await session.execute(
        delete(MentionRow).where(
            MentionRow.owner_id == owner, MentionRow.note_id == note_id
        )
    )
    await drop_unmentioned(session, owner)


async def links_touching(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> Sequence[LinkRow]:
    """Every link from or to the note, oldest first."""
    rows = await session.scalars(
        select(LinkRow)
        .where(
            LinkRow.owner_id == owner,
            or_(LinkRow.from_id == note_id, LinkRow.to_id == note_id),
        )
        .order_by(LinkRow.created_at, LinkRow.id)
    )
    return rows.all()


async def ai_links_from(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> Sequence[LinkRow]:
    links = await links_touching(session, owner, note_id)
    return [x for x in links if x.from_id == note_id and x.origin == Origin.AI]


async def all_entities(session: AsyncSession, owner: AccountId) -> Sequence[EntityRow]:
    rows = await session.scalars(
        select(EntityRow)
        .where(EntityRow.owner_id == owner)
        .order_by(EntityRow.created_at, EntityRow.id)
    )
    return rows.all()


async def all_mentions(session: AsyncSession, owner: AccountId) -> Sequence[MentionRow]:
    rows = await session.scalars(
        select(MentionRow)
        .where(MentionRow.owner_id == owner)
        .order_by(MentionRow.created_at, MentionRow.id)
    )
    return rows.all()


async def all_links(session: AsyncSession, owner: AccountId) -> Sequence[LinkRow]:
    """Oldest first."""
    rows = await session.scalars(
        select(LinkRow)
        .where(LinkRow.owner_id == owner)
        .order_by(LinkRow.created_at, LinkRow.id)
    )
    return rows.all()
