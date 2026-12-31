"""Deleting an account: the password check, then everything it owns."""

import asyncio
from dataclasses import dataclass

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts import attempts, passwords, repository
from sonder.accounts.schemas import AccountId, WrongCredentialsError
from sonder.database.owned_rows_service import remove_jobs, remove_owned_rows
from sonder.database.service import Database


@dataclass(frozen=True)
class ConfirmedOwner:
    """An account whose password was just given."""

    id: AccountId
    email: str
    password_hash: str


async def confirm_password(
    database: Database, owner: AccountId, password: SecretStr, address: str
) -> ConfirmedOwner:
    """Raises WrongCredentialsError. Wrong tries are limited as at sign-in."""
    async with database.transaction() as session:
        row = await repository.account_of(session, owner)
    if row is None:
        raise WrongCredentialsError
    limits = attempts.password_limits(row.email, address)
    async with database.transaction() as session:
        tries = await attempts.count_try(session, limits)
    matches = await asyncio.to_thread(
        passwords.password_matches, row.password_hash, password.get_secret_value()
    )
    if not matches:
        raise WrongCredentialsError
    async with database.transaction() as session:
        await attempts.take_back(session, tries)
    return ConfirmedOwner(owner, row.email, row.password_hash)


async def remove_account(session: AsyncSession, confirmed: ConfirmedOwner) -> None:
    """In the caller's transaction: every row goes, or none does.

    Raises WrongCredentialsError if the password changed since it was checked.
    """
    # Nothing more can be added for the account until this ends.
    current = await repository.lock_account(session, confirmed.id)
    if current != confirmed.password_hash:
        raise WrongCredentialsError
    await remove_owned_rows(session, confirmed.id)
    await repository.remove_account(session, confirmed.id)
    await remove_jobs(session, confirmed.id)
    for limit in attempts.password_limits(confirmed.email, ""):
        await attempts.forget(session, limit)
