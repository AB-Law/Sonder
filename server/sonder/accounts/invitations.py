"""Reads and writes invitations, inside a transaction the caller opens.

Using one removes it, so it works once. Only its hash is stored.
"""

from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.tables import InvitationRow


async def add(session: AsyncSession, token_hash: bytes, lasts: timedelta) -> None:
    await session.execute(
        insert(InvitationRow).values(
            token_hash=token_hash, expires_at=func.now() + lasts
        )
    )


async def is_open(session: AsyncSession, token_hash: bytes) -> bool:
    """Whether it was made, has not been used and has not expired."""
    found = await session.scalar(
        select(InvitationRow.token_hash).where(
            InvitationRow.token_hash == token_hash,
            InvitationRow.expires_at > func.now(),
        )
    )
    return found is not None


async def use(session: AsyncSession, token_hash: bytes) -> bool:
    """False if it cannot be used. Undone if the transaction is."""
    used = await session.scalar(
        delete(InvitationRow)
        .where(
            InvitationRow.token_hash == token_hash,
            InvitationRow.expires_at > func.now(),
        )
        .returning(InvitationRow.token_hash)
    )
    return used is not None


async def remove_expired(session: AsyncSession) -> None:
    await session.execute(
        delete(InvitationRow).where(InvitationRow.expires_at <= func.now())
    )
