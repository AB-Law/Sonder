"""What a space does when a note type is deleted: its block for it goes too."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.spaces import repository


async def forget_type_blocks(
    session: AsyncSession, owner: AccountId, type_id: UUID
) -> None:
    """A step of the transaction that deletes the type."""
    for row in await repository.space_rows(session, owner):
        blocks = repository.to_space(row).blocks
        kept = tuple(block for block in blocks if block.note_type_id != type_id)
        if kept != blocks:
            await repository.set_blocks(session, owner, row.id, kept)
