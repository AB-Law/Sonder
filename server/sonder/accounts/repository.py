"""Reads and writes the account tables, inside a transaction the caller opens."""

from collections.abc import Sequence
from datetime import timedelta

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.tables import AccountRow, SignInRow

# A number of our own for the lock that lets one first account through.
_FIRST_ACCOUNT_LOCK = 308


async def lock_first_account(session: AsyncSession) -> None:
    """Held until the transaction ends, so two cannot both be the first."""
    await session.execute(select(func.pg_advisory_xact_lock(_FIRST_ACCOUNT_LOCK)))


async def add_account(
    session: AsyncSession, name: str, email: str, password_hash: str
) -> int | None:
    """The new ID, or None if the email is taken. Safe when two arrive at once."""
    return await session.scalar(
        insert(AccountRow)
        .values(name=name, email=email, password_hash=password_hash)
        .on_conflict_do_nothing(index_elements=[AccountRow.email])
        .returning(AccountRow.id)
    )


async def account_ids(session: AsyncSession) -> Sequence[int]:
    """Oldest first."""
    found = await session.scalars(select(AccountRow.id).order_by(AccountRow.id))
    return found.all()


async def account_with_email(session: AsyncSession, email: str) -> AccountRow | None:
    return await session.scalar(select(AccountRow).where(AccountRow.email == email))


async def account_of(session: AsyncSession, account_id: int) -> AccountRow | None:
    return await session.get(AccountRow, account_id)


async def locked_password_hash(session: AsyncSession, account_id: int) -> str | None:
    """The hash now, which cannot change until this transaction ends."""
    return await session.scalar(
        select(AccountRow.password_hash)
        .where(AccountRow.id == account_id)
        .with_for_update(read=True)
    )


async def lock_account(session: AsyncSession, account_id: int) -> str | None:
    """The hash now. No row can be added for the account until the end."""
    return await session.scalar(
        select(AccountRow.password_hash)
        .where(AccountRow.id == account_id)
        .with_for_update()
    )


async def remove_account(session: AsyncSession, account_id: int) -> None:
    await session.execute(delete(AccountRow).where(AccountRow.id == account_id))


async def set_password_hash(
    session: AsyncSession, account_id: int, password_hash: str
) -> bool:
    """False if there is no such account."""
    changed = await session.scalar(
        update(AccountRow)
        .where(AccountRow.id == account_id)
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
    session: AsyncSession, account_id: int, token_hash: bytes, lasts: timedelta
) -> None:
    await session.execute(
        insert(SignInRow).values(
            token_hash=token_hash,
            account_id=account_id,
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


async def show_schedule(session: AsyncSession, account_id: int, shown: bool) -> None:
    await session.execute(
        update(AccountRow)
        .where(AccountRow.id == account_id)
        .values(schedule_shown=shown)
    )
