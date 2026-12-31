"""Set a new password: `python -m sonder.cli.reset_password`.

With several accounts, add `--account <email>`.

The password is only ever typed at a hidden prompt. It is never an argument, so
it cannot end up in the shell's history or the list of running programs.
"""

import asyncio
import getpass
import sys
import warnings
from collections.abc import Callable

from pydantic import SecretStr
from sqlalchemy.exc import SQLAlchemyError

from sonder.accounts.service import (
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    Accounts,
    NoAccountError,
    PasswordLengthError,
)
from sonder.cli.account_choice import (
    NO_ACCOUNT,
    NoSuchChoiceError,
    account_line,
    chosen_account,
    split_account,
)
from sonder.database.service import Database
from sonder.settings import Settings

Ask = Callable[[str], str]

RULE = f"A password has {PASSWORD_MIN_LENGTH} to {PASSWORD_MAX_LENGTH} characters."
NOT_HIDDEN = "Run this in a terminal that can hide what you type."
NO_DATABASE = "The database did not answer. Check that it is running, then try again."


class _NotChangedError(Exception):
    """Why the password was left as it was, in words for the person."""


def ask_hidden(prompt: str) -> str:
    """Read without showing what is typed, or not at all."""
    with warnings.catch_warnings():
        # Without this, getpass warns and then shows the password as it is typed.
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            return getpass.getpass(prompt)
        except getpass.GetPassWarning:
            raise _NotChangedError(NOT_HIDDEN) from None


def _new_password(ask: Ask) -> SecretStr:
    first = ask("New password: ")
    if ask("Type it again: ") != first:
        raise _NotChangedError("The two passwords are not the same.")
    return SecretStr(first)


def _reset(
    runner: asyncio.Runner, accounts: Accounts, ask: Ask, email: str | None
) -> None:
    try:
        account = runner.run(chosen_account(accounts, email))
    except NoSuchChoiceError as reason:
        raise _NotChangedError(str(reason)) from None
    print(account_line(account))
    print(RULE)
    # Asked between the runs: inside one, Ctrl+C would not stop the prompt.
    password = _new_password(ask)
    try:
        runner.run(accounts.reset_password(account.id, password))
    except PasswordLengthError:
        raise _NotChangedError(RULE) from None
    except NoAccountError:
        raise _NotChangedError(NO_ACCOUNT) from None


def run(settings: Settings, ask: Ask = ask_hidden, email: str | None = None) -> int:
    """Returns the exit status: 0 only if the password was changed."""
    database = Database(settings.database_url)
    with asyncio.Runner() as runner:
        try:
            _reset(runner, Accounts(database), ask, email)
        except _NotChangedError as reason:
            print(f"{reason} Nothing was changed.", file=sys.stderr)
            return 1
        except (KeyboardInterrupt, EOFError):
            print("\nStopped. Nothing was changed.", file=sys.stderr)
            return 1
        except SQLAlchemyError:
            # The details are left out: they can hold the new password's hash.
            print(NO_DATABASE, file=sys.stderr)
            return 1
        finally:
            runner.run(database.close())
    print(
        "Password changed. Its browsers are all signed out. Sign in with the new one."
    )
    print("If wrong tries had locked it, wait 15 minutes first.")
    return 0


def main(arguments: list[str]) -> int:
    chosen = split_account(arguments)
    if chosen.rest:
        # Not repeated back: someone may have typed the password here.
        print(
            "This command only takes --account <email>. It asks for the password.",
            file=sys.stderr,
        )
        return 2
    return run(Settings(), email=chosen.email)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
