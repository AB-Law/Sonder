"""Reads and writes the account tables, inside a transaction the caller opens."""

from datetime import timedelta

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.tables import ACCOUNT_ID, AccountRow, SignInRow


async def add_account(
    session: AsyncSession, name: str, email: str, password_hash: str
) -> bool:
    """False if there is already an account. Safe when two arrive at once."""
    added = await session.scalar(
        insert(AccountRow)
        .values(id=ACCOUNT_ID, name=name, email=email, password_hash=password_hash)
        .on_conflict_do_nothing()
        .returning(AccountRow.id)
    )
    return added is not None


async def account(session: AsyncSession) -> AccountRow | None:
    return await session.get(AccountRow, ACCOUNT_ID)


async def account_of(session: AsyncSession, account_id: int) -> AccountRow | None:
    return await session.get(AccountRow, account_id)


async def locked_password_hash(session: AsyncSession) -> str | None:
    """The hash now, which cannot change until this transaction ends."""
    return await session.scalar(
        select(AccountRow.password_hash)
        .where(AccountRow.id == ACCOUNT_ID)
        .with_for_update(read=True)
    )


async def set_password_hash(session: AsyncSession, password_hash: str) -> bool:
    """False if there is no account to change."""
    changed = await session.scalar(
        update(AccountRow)
        .where(AccountRow.id == ACCOUNT_ID)
        .values(password_hash=password_hash)
        .returning(AccountRow.id)
    )
    return changed is not None


async def set_preferences(
    session: AsyncSession, account_id: int, theme: str, time_zone: str | None
) -> None:
    await session.execute(
        update(AccountRow)
        .where(AccountRow.id == account_id)
        .values(theme=theme, time_zone=time_zone)
    )


async def add_sign_in(
    session: AsyncSession, token_hash: bytes, lasts: timedelta
) -> None:
    await session.execute(
        insert(SignInRow).values(
            token_hash=token_hash,
            account_id=ACCOUNT_ID,
            # The database's clock sets the end, and the same clock checks it.
            expires_at=func.now() + lasts,
        )
    )


async def signed_in_account(
    session: AsyncSession, token_hash: bytes
) -> AccountRow | None:
    return await session.scalar(
        select(AccountRow)
        .join(SignInRow, SignInRow.account_id == AccountRow.id)
        .where(SignInRow.token_hash == token_hash, SignInRow.expires_at > func.now())
    )


async def remove_sign_in(session: AsyncSession, token_hash: bytes) -> None:
    await session.execute(delete(SignInRow).where(SignInRow.token_hash == token_hash))


async def remove_all_sign_ins(session: AsyncSession, account_id: int) -> None:
    await session.execute(delete(SignInRow).where(SignInRow.account_id == account_id))


async def remove_expired_sign_ins(session: AsyncSession) -> None:
    await session.execute(delete(SignInRow).where(SignInRow.expires_at <= func.now()))
