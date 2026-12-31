"""The data that goes into and out of the accounts module, and what can go wrong."""

from enum import StrEnum
from typing import Annotated, NewType

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    StringConstraints,
)

from sonder.accounts.time_zones import known_time_zones

# Which account something belongs to. A type of its own, so that no other
# number can be passed where an owner is meant.
AccountId = NewType("AccountId", int)

PASSWORD_MIN_LENGTH = 15
# Far above any real password, so hashing a huge text cannot stall the app.
PASSWORD_MAX_LENGTH = 1024

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
# Only a shape check: Sonder never sends email. Lower case, so that capitals do
# not matter when signing in.
Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+$",
    ),
]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class NewAccount(Frozen):
    name: Name
    email: Email
    # SecretStr shows as stars if it is ever printed or logged.
    password: SecretStr
    # The code a hosted server asks for. A copy that is not hosted ignores it.
    invitation: SecretStr | None = None


class Credentials(Frozen):
    email: Email
    password: SecretStr


class Account(Frozen):
    """What may be shown about the account. It has no password in any form."""

    # Names the owner of what is stored. It is not sent to the browser.
    id: AccountId = Field(exclude=True)
    name: str
    email: str


class SignedIn(Frozen):
    account: Account
    # Proves who the browser is. Only the cookie ever holds it.
    token: SecretStr


def _check_time_zone(name: str) -> str:
    if name not in known_time_zones():
        raise ValueError("unknown time zone")
    return name


TimeZone = Annotated[str, AfterValidator(_check_time_zone)]


class Theme(StrEnum):
    """Light or dark, or whatever the computer is set to."""

    SYSTEM = "system"
    LIGHT = "light"
    DARK = "dark"


class Preferences(Frozen):
    """How the account wants the app to behave."""

    theme: Theme
    # Nothing until the app first learns the computer's time zone.
    time_zone: TimeZone | None


class AccountError(Exception):
    """The accounts module refused the request. Nothing was changed."""


class RegistrationClosedError(AccountError):
    """This copy is not hosted, and already has its one account."""


class EmailTakenError(AccountError):
    """Another account on this server has that email."""


class WhichAccountError(AccountError):
    """There are several accounts, and a command was not told which."""


class UnknownAccountError(AccountError):
    """No account has that email."""


class InvitationError(AccountError):
    """A hosted server was given no invitation that can be used."""


class TooManyAttemptsError(AccountError):
    """Too many wrong tries lately. Trying again later works."""


class WrongCredentialsError(AccountError):
    """The email or the password is wrong. It does not say which."""


class NoAccountError(AccountError):
    """There is no account yet."""


class PasswordLengthError(AccountError):
    """A new password is too short or too long."""
