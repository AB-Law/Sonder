"""Which world each note is in, and moving notes between worlds.

A world is real life, or a separate space's own. The database refuses a move
that would leave a link or a space membership across two worlds.
"""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.tables import ObjectRow


async def worlds_of(
    session: AsyncSession, owner: AccountId, note_ids: Collection[UUID]
) -> dict[UUID, UUID]:
    """The world of each of these notes that the owner has."""
    rows = await session.execute(
        select(ObjectRow.id, ObjectRow.world_id).where(
            ObjectRow.owner_id == owner, ObjectRow.id.in_(note_ids)
        )
    )
    return {note_id: world_id for note_id, world_id in rows}


async def move_to_world(
    session: AsyncSession,
    owner: AccountId,
    note_ids: Collection[UUID],
    world_id: UUID,
) -> None:
    """The caller locks the notes first. Another account's note is left alone."""
    await session.execute(
        update(ObjectRow)
        .where(ObjectRow.owner_id == owner, ObjectRow.id.in_(note_ids))
        .values(world_id=world_id)
    )
