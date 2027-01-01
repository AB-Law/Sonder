"""What is asked of a link that is stored already."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph import repository
from sonder.graph.schemas import (
    Link,
    LinkIdReusedError,
    LinkNotFoundError,
    NewLink,
)
from sonder.graph.tables import LinkRow
from sonder.graph.views import to_link


async def existing_link(
    session: AsyncSession, owner: AccountId, link_id: UUID
) -> LinkRow:
    row = await repository.by_id(session, owner, link_id)
    if row is None:
        raise LinkNotFoundError(link_id)
    return row


def same_link(stored: LinkRow, sent: NewLink) -> Link:
    """The stored link, if it joins what was sent. It may since have been renamed."""
    ends = (stored.from_id, stored.to_id, stored.passage_id)
    if ends != (sent.from_note_id, sent.to_note_id, sent.passage_id):
        raise LinkIdReusedError(sent.link_id)
    return to_link(stored)
