"""The public side of the accounts module."""

import asyncio

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts import passwords, repository
from sonder.accounts.schemas import (
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    Account,
    AccountError,
    AccountId,
    Credentials,
    NewAccount,
    NoAccountError,
    PasswordLengthError,
    Preferences,
    RegistrationClosedError,
    SignedIn,
    Theme,
    WrongCredentialsError,
)
from sonder.accounts.tables import ACCOUNT_ID, AccountRow
from sonder.accounts.tokens import SIGN_IN_LASTS, new_token, token_hash
from sonder.database.service import Database

__all__ = [
    "PASSWORD_MAX_LENGTH",
    "PASSWORD_MIN_LENGTH",
    "SIGN_IN_LASTS",
    "Account",
    "AccountError",
    "AccountId",
    "Accounts",
    "Credentials",
    "NewAccount",
    "NoAccountError",
    "PasswordLengthError",
    "Preferences",
    "RegistrationClosedError",
    "SignedIn",
    "Theme",
    "WrongCredentialsError",
]

# Checked when the email is wrong, so that both mistakes take as long.
_NO_ACCOUNT_HASH = passwords.hash_password("no account has this password")


class Accounts:
    """The one account: registering, signing in and out, password, preferences."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def is_registered(self) -> bool:
        async with self._database.transaction() as session:
            return await repository.account(session) is not None

    async def owner_id(self) -> AccountId | None:
        """Whose the writing is, for a command run on this computer."""
        async with self._database.transaction() as session:
            row = await repository.account(session)
        return AccountId(row.id) if row else None

    async def register(self, new: NewAccount) -> SignedIn:
        """Create the account and sign in. Only works once per copy."""
        password = new.password.get_secret_value()
        passwords.check_new_password(password)
        hashed = await asyncio.to_thread(passwords.hash_password, password)
        async with self._database.transaction() as session:
            if not await repository.add_account(session, new.name, new.email, hashed):
                raise RegistrationClosedError
            account = Account(id=AccountId(ACCOUNT_ID), name=new.name, email=new.email)
            return await _sign_in(session, account)

    async def sign_in(self, credentials: Credentials) -> SignedIn:
        async with self._database.transaction() as session:
            row = await repository.account(session)
        found = row if row is not None and row.email == credentials.email else None
        # Outside the transaction, so a slow check holds no database connection.
        matches = await asyncio.to_thread(
            passwords.password_matches,
            found.password_hash if found else _NO_ACCOUNT_HASH,
            credentials.password.get_secret_value(),
        )
        if found is None or not matches:
            raise WrongCredentialsError
        async with self._database.transaction() as session:
            # A reset may have finished while the old password was being checked.
            current = await repository.locked_password_hash(session)
            if current != found.password_hash:
                raise WrongCredentialsError
            await repository.remove_expired_sign_ins(session)
            return await _sign_in(session, _to_account(found))

    async def sign_out(self, token: str) -> None:
        """Forget this browser. A token that is not signed in changes nothing."""
        async with self._database.transaction() as session:
            await repository.remove_sign_in(session, token_hash(token))

    async def reset_password(self, new: SecretStr) -> None:
        """Set a new password without the old one, and end every sign-in.

        Only for someone who already controls this computer: never call it from
        a web request.
        """
        password = new.get_secret_value()
        passwords.check_new_password(password)
        hashed = await asyncio.to_thread(passwords.hash_password, password)
        async with self._database.transaction() as session:
            if not await repository.set_password_hash(session, hashed):
                raise NoAccountError
            await repository.remove_all_sign_ins(session, ACCOUNT_ID)

    async def preferences(self, owner: AccountId) -> Preferences:
        async with self._database.transaction() as session:
            row = await repository.account_of(session, owner)
        if row is None:
            raise LookupError("The signed-in account does not exist.")
        return Preferences(theme=Theme(row.theme), time_zone=row.time_zone)

    async def set_preferences(self, owner: AccountId, chosen: Preferences) -> None:
        async with self._database.transaction() as session:
            await repository.set_preferences(
                session, owner, chosen.theme, chosen.time_zone
            )

    async def signed_in(self, token: str) -> Account | None:
        """The account this token is signed in to, if it still is."""
        async with self._database.transaction() as session:
            row = await repository.signed_in_account(session, token_hash(token))
            return _to_account(row) if row else None


async def _sign_in(session: AsyncSession, account: Account) -> SignedIn:
    token = new_token()
    await repository.add_sign_in(session, token_hash(token), SIGN_IN_LASTS)
    return SignedIn.model_validate({"account": account, "token": token})


def _to_account(row: AccountRow) -> Account:
    return Account(id=AccountId(row.id), name=row.name, email=row.email)
