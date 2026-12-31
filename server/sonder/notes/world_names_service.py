"""The name of every note in one world. For telling what already has a note."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.references import as_name
from sonder.notes.tables import ObjectRow, PassageRow


async def names_in_world(
    session: AsyncSession, owner: AccountId, world_id: UUID
) -> frozenset[str]:
    """One query, whatever the number of notes."""
    texts = await session.scalars(
        select(PassageRow.text)
        .join(ObjectRow, ObjectRow.id == PassageRow.object_id)
        .where(
            ObjectRow.owner_id == owner,
            ObjectRow.world_id == world_id,
            PassageRow.position.is_not(None),
            func.btrim(PassageRow.text, " \t\n") != "",
        )
        .ext(distinct_on(PassageRow.object_id))
        .order_by(PassageRow.object_id, PassageRow.position)
    )
    return frozenset(as_name(text) for text in texts)
