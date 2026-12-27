"""The data that goes into and out of the accounts module, and what can go wrong."""

from typing import Annotated, NewType

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints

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


class AccountError(Exception):
    """The accounts module refused the request. Nothing was changed."""


class RegistrationClosedError(AccountError):
    """This copy already has its one account."""


class WrongCredentialsError(AccountError):
    """The email or the password is wrong. It does not say which."""


class PasswordLengthError(AccountError):
    """A new password is too short or too long."""
