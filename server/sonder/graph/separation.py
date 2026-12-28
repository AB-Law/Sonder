"""Which notes of a group are linked to a note outside it."""

from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.schemas import LinkKind, ReviewState
from sonder.graph.tables import LinkRow
from sonder.notes.service import worlds_of


async def linked_outside(
    session: AsyncSession, owner: AccountId, note_ids: frozenset[UUID]
) -> frozenset[UUID]:
    """Those whose links stop them going to another world without the other end.

    "Based on" links and rejected suggestions do not count, nor does a link to
    a note that was deleted.
    """
    rows = await session.execute(
        select(LinkRow.from_id, LinkRow.to_id).where(
            LinkRow.owner_id == owner,
            LinkRow.kind != LinkKind.BASED_ON,
            LinkRow.review_state != ReviewState.REJECTED,
            or_(LinkRow.from_id.in_(note_ids), LinkRow.to_id.in_(note_ids)),
        )
    )
    crossing = [
        (end, other)
        for from_id, to_id in rows
        for end, other in ((from_id, to_id), (to_id, from_id))
        if end in note_ids and other not in note_ids
    ]
    existing = await worlds_of(session, owner, {other for _, other in crossing})
    return frozenset(end for end, other in crossing if other in existing)
