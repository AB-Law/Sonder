"""The public side of the accounts module."""

import asyncio

from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts import attempts, invitations, passwords, repository
from sonder.accounts.schemas import (
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    Account,
    AccountError,
    AccountId,
    Credentials,
    EmailTakenError,
    InvitationError,
    NewAccount,
    NoAccountError,
    PasswordLengthError,
    Preferences,
    RegistrationClosedError,
    SignedIn,
    Theme,
    TooManyAttemptsError,
    UnknownAccountError,
    WhichAccountError,
    WrongCredentialsError,
)
from sonder.accounts.tables import AccountRow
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
    "EmailTakenError",
    "InvitationError",
    "NewAccount",
    "NoAccountError",
    "PasswordLengthError",
    "Preferences",
    "RegistrationClosedError",
    "SignedIn",
    "Theme",
    "TooManyAttemptsError",
    "UnknownAccountError",
    "WhichAccountError",
    "WrongCredentialsError",
]

# Where a request came from, when nothing better is known.
UNKNOWN_ADDRESS = "unknown"
# Checked when the email is wrong, so that both mistakes take as long.
_NO_ACCOUNT_HASH = passwords.hash_password("no account has this password")


class Accounts:
    """Accounts: registering, signing in and out, passwords, preferences."""

    def __init__(self, database: Database, *, hosted: bool = False) -> None:
        self._database = database
        self._hosted = hosted

    @property
    def hosted(self) -> bool:
        """Whether this server holds many invited accounts."""
        return self._hosted

    async def is_registered(self) -> bool:
        """Whether there is any account."""
        return bool(await self.owner_ids())

    async def owner_ids(self) -> tuple[AccountId, ...]:
        """Every account's, oldest first, for work done for all of them."""
        async with self._database.transaction() as session:
            found = await repository.account_ids(session)
        return tuple(AccountId(account_id) for account_id in found)

    async def for_command(self, email: str | None) -> Account:
        """The account a command acts on. No email is enough if there is one."""
        async with self._database.transaction() as session:
            ids = await repository.account_ids(session)
            if not ids:
                raise NoAccountError
            if email is not None:
                wanted = email.strip().lower()
                row = await repository.account_with_email(session, wanted)
            elif len(ids) == 1:
                row = await repository.account_of(session, ids[0])
            else:
                raise WhichAccountError
        if row is None:
            raise UnknownAccountError
        return _to_account(row)

    async def register(
        self, new: NewAccount, address: str = UNKNOWN_ADDRESS
    ) -> SignedIn:
        """Create an account and sign in.

        A copy that is not hosted does this once. A hosted server needs an
        invitation each time, and uses it up.
        """
        password = new.password.get_secret_value()
        passwords.check_new_password(password)
        invitation = await self._open_invitation(new, address)
        hashed = await asyncio.to_thread(passwords.hash_password, password)
        async with self._database.transaction() as session:
            if invitation is None:
                await repository.lock_first_account(session)
                if await repository.account_ids(session):
                    raise RegistrationClosedError
            elif not await invitations.use(session, invitation):
                raise InvitationError
            added = await repository.add_account(session, new.name, new.email, hashed)
            if added is None:
                # Raising undoes the transaction, so the invitation still works.
                raise EmailTakenError
            account = Account(id=AccountId(added), name=new.name, email=new.email)
            return await _sign_in(session, account)

    async def _open_invitation(self, new: NewAccount, address: str) -> bytes | None:
        """The hash of a usable invitation, or None if none is needed."""
        if not self._hosted:
            return None
        if new.invitation is None:
            raise InvitationError
        invitation = token_hash(new.invitation.get_secret_value().strip())
        limits = attempts.invitation_limits(address)
        async with self._database.transaction() as session:
            tries = await attempts.count_try(session, limits)
        async with self._database.transaction() as session:
            if not await invitations.is_open(session, invitation):
                raise InvitationError
            await attempts.take_back(session, tries)
        return invitation

    async def sign_in(
        self, credentials: Credentials, address: str = UNKNOWN_ADDRESS
    ) -> SignedIn:
        limits = attempts.password_limits(credentials.email, address)
        async with self._database.transaction() as session:
            tries = await attempts.count_try(session, limits)
        async with self._database.transaction() as session:
            found = await repository.account_with_email(session, credentials.email)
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
            current = await repository.locked_password_hash(session, found.id)
            if current != found.password_hash:
                raise WrongCredentialsError
            await attempts.forget(session, limits[0])
            await attempts.take_back(session, tries)
            await repository.remove_expired_sign_ins(session)
            return await _sign_in(session, _to_account(found))

    async def sign_out(self, token: str) -> None:
        """Forget this browser. A token that is not signed in changes nothing."""
        async with self._database.transaction() as session:
            await repository.remove_sign_in(session, token_hash(token))

    async def reset_password(self, owner: AccountId, new: SecretStr) -> None:
        """Set a new password without the old one, and end its every sign-in.

        Only for someone who already controls this computer: never call it from
        a web request.
        """
        password = new.get_secret_value()
        passwords.check_new_password(password)
        hashed = await asyncio.to_thread(passwords.hash_password, password)
        async with self._database.transaction() as session:
            if not await repository.set_password_hash(session, owner, hashed):
                raise NoAccountError
            await repository.remove_all_sign_ins(session, owner)

    async def preferences(self, owner: AccountId) -> Preferences:
        async with self._database.transaction() as session:
            row = await repository.account_of(session, owner)
        if row is None:
            raise LookupError("The signed-in account does not exist.")
        return Preferences(theme=Theme(row.theme), time_zone=row.time_zone)

    async def schedule_shown(self, owner: AccountId) -> bool:
        async with self._database.transaction() as session:
            row = await repository.account_of(session, owner)
        return row is not None and row.schedule_shown

    async def show_schedule(self, owner: AccountId, shown: bool) -> None:
        async with self._database.transaction() as session:
            await repository.show_schedule(session, owner, shown)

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
    await repository.add_sign_in(session, account.id, token_hash(token), SIGN_IN_LASTS)
    return SignedIn.model_validate({"account": account, "token": token})


def _to_account(row: AccountRow) -> Account:
    return Account(id=AccountId(row.id), name=row.name, email=row.email)
