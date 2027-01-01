"""The links you made, kept while their note is in the bin.

What AI found is not kept: it reads a restored note again.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.schemas import Frozen, LinkKind, Origin, ReviewState
from sonder.graph.tables import LinkRow
from sonder.notes.service import worlds_of


class BinnedLink(Frozen):
    id: UUID
    from_note_id: UUID
    to_note_id: UUID
    passage_id: UUID | None
    kind: LinkKind
    review_state: ReviewState
    created_at: datetime


async def read_links_for_bin(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> tuple[BinnedLink, ...]:
    """From and to the note. Call it before the graph forgets the note."""
    rows = await session.scalars(
        select(LinkRow).where(
            LinkRow.owner_id == owner,
            LinkRow.origin == Origin.YOU.value,
            or_(LinkRow.from_id == note_id, LinkRow.to_id == note_id),
        )
    )
    return tuple(
        BinnedLink(
            id=row.id,
            from_note_id=row.from_id,
            to_note_id=row.to_id,
            passage_id=row.passage_id,
            kind=LinkKind(row.kind),
            review_state=ReviewState(row.review_state),
            created_at=row.created_at,
        )
        for row in rows
    )


async def put_links_back(
    session: AsyncSession,
    owner: AccountId,
    note_id: UUID,
    links: tuple[BinnedLink, ...],
) -> None:
    """Call it after the note is back. A link from a note that is gone is left
    out, and so is one that would cross into another world.
    """
    ends = {end for link in links for end in (link.from_note_id, link.to_note_id)}
    worlds = await worlds_of(session, owner, ends)
    for link in links:
        source = worlds.get(link.from_note_id)
        if source is None or worlds.get(link.to_note_id, source) != source:
            continue
        added = insert(LinkRow).values(
            id=link.id,
            owner_id=owner,
            from_id=link.from_note_id,
            to_id=link.to_note_id,
            passage_id=link.passage_id,
            kind=link.kind.value,
            origin=Origin.YOU.value,
            review_state=link.review_state.value,
            created_at=link.created_at,
        )
        await session.execute(added.on_conflict_do_nothing())
