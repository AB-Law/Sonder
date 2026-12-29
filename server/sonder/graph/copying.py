"""The links a copy of a note starts with.

Only accepted links from the original are copied: those to notes of the world
the copy goes to, and "based on" links out of it. A link in the text to any
other note is stored as "based on" when the copy is next opened, as for any
link out of a separate world.
"""

from collections.abc import Collection, Mapping
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.schemas import LinkKind, ReviewState
from sonder.graph.tables import LinkRow
from sonder.notes.service import ParagraphKey


async def copy_links(
    session: AsyncSession,
    owner: AccountId,
    copies: Mapping[UUID, UUID],
    together: Collection[UUID],
    paragraphs: Collection[ParagraphKey],
) -> None:
    """Copy links from each original to its copy. The copies must be stored.

    `together` is every note that will be in the copies' world, by its new ID,
    and `paragraphs` those the copies have. A link whose paragraph is no longer
    in the text is left behind.
    """
    rows = await session.scalars(
        select(LinkRow).where(
            LinkRow.owner_id == owner,
            LinkRow.from_id.in_(copies),
            LinkRow.review_state == ReviewState.ACCEPTED,
        )
    )
    for row in rows.all():
        source = copies[row.from_id]
        target = copies.get(row.to_id, row.to_id)
        if target not in together and row.kind != LinkKind.BASED_ON:
            continue
        if row.passage_id is not None and (source, row.passage_id) not in paragraphs:
            continue
        session.add(
            LinkRow(
                id=uuid4(),
                owner_id=owner,
                from_id=source,
                to_id=target,
                passage_id=row.passage_id,
                reason=row.reason,
                quote=row.quote,
                to_quote=row.to_quote,
                to_passage_id=row.to_passage_id,
                kind=row.kind,
                origin=row.origin,
                review_state=row.review_state,
            )
        )
