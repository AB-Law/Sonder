"""Which account a command acts on: `--account <email>`.

It can be left out while there is only one account. What was typed is never
printed back, in case it was not an email.
"""

from dataclasses import dataclass

from sonder.accounts.service import (
    Account,
    Accounts,
    NoAccountError,
    UnknownAccountError,
    WhichAccountError,
)

OPTION = "--account"
NO_ACCOUNT = "There is no account yet. Create it in the web app."
WHICH = f"There are several accounts. Say which one: {OPTION} <email>."
UNKNOWN = "No account has that email."


@dataclass(frozen=True)
class Chosen:
    # None if the command was not told.
    email: str | None
    # The arguments that are left.
    rest: tuple[str, ...]


class NoSuchChoiceError(Exception):
    """Why no account was chosen, in words for the person."""


def split_account(arguments: list[str]) -> Chosen:
    """Takes `--account <email>` out of the arguments, if it is there."""
    if OPTION not in arguments:
        return Chosen(None, tuple(arguments))
    place = arguments.index(OPTION)
    value = arguments[place + 1 : place + 2]
    if not value:
        return Chosen(None, tuple(arguments))
    return Chosen(value[0], (*arguments[:place], *arguments[place + 2 :]))


async def chosen_account(accounts: Accounts, email: str | None) -> Account:
    try:
        return await accounts.for_command(email)
    except NoAccountError:
        raise NoSuchChoiceError(NO_ACCOUNT) from None
    except WhichAccountError:
        raise NoSuchChoiceError(WHICH) from None
    except UnknownAccountError:
        raise NoSuchChoiceError(UNKNOWN) from None


def account_line(account: Account) -> str:
    return f"Account: {account.email}"
