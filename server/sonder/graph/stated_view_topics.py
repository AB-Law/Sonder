"""The topics AI found that one note mentions."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.families import families
from sonder.graph.found_tables import MentionRow
from sonder.graph.schemas import Origin, ReviewState
from sonder.graph.stated_view_schemas import Topic
from sonder.graph.tables import LinkRow


async def item_topics(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> list[Topic]:
    """The people, places and ideas mentioned, merged ones as one."""
    found = await session.scalars(
        select(MentionRow.entity_id)
        .where(MentionRow.owner_id == owner, MentionRow.note_id == note_id)
        .order_by(MentionRow.created_at, MentionRow.id)
    )
    items = await families(session, owner)
    heads = {items.head(entity_id).id: None for entity_id in found}
    topics: list[Topic] = []
    for head_id in heads:
        head = items.head(head_id)
        others = (x.name for x in items.members(head_id) if x.name != head.name)
        topics.append(Topic(name=head.name, also=tuple(dict.fromkeys(others))))
    return topics


async def linked_note_ids(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> list[UUID]:
    """The notes AI linked a name in this one to. A related note is not named."""
    rows = await session.scalars(
        select(LinkRow.to_id)
        .where(
            LinkRow.owner_id == owner,
            LinkRow.from_id == note_id,
            LinkRow.origin == Origin.AI.value,
            LinkRow.review_state == ReviewState.ACCEPTED.value,
            LinkRow.reason.is_(None),
        )
        .order_by(LinkRow.created_at, LinkRow.id)
    )
    return list(dict.fromkeys(rows))
