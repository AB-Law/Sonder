"""Load a JSON export: `python -m sonder.cli.import_json <file.zip>`.

Only into an account with no writing yet. With several accounts, add
`--account <email>`.
"""

import asyncio
import sys
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

from sonder.accounts.service import Accounts
from sonder.cli.account_choice import (
    NoSuchChoiceError,
    account_line,
    chosen_account,
    split_account,
)
from sonder.database.service import Database
from sonder.library.service import Imported, ImportRefusedError, Imports
from sonder.settings import Settings

USAGE = "Give the zip file of a JSON export, and --account <email> if asked."
UNREADABLE = "That file could not be opened, or an image could not be saved."
NO_DATABASE = "The database did not answer. Check that it is running, then try again."


async def _load(
    database: Database, folder: Path, source: Path, email: str | None
) -> Imported:
    try:
        account = await chosen_account(Accounts(database), email)
    except NoSuchChoiceError as reason:
        raise ImportRefusedError(str(reason)) from None
    print(account_line(account))
    return await Imports(database, folder).load(account.id, source)


async def _import(settings: Settings, source: Path, email: str | None) -> Imported:
    database = Database(settings.database_url)
    try:
        return await _load(database, settings.files_dir, source, email)
    finally:
        await database.close()


def _report(done: Imported) -> None:
    print(f"Imported {done.notes} notes and {done.images} images.")
    if done.missing_images:
        print(f"{done.missing_images} images were already missing from the export.")


def run(settings: Settings, source: Path, email: str | None = None) -> int:
    """Returns the exit status: 0 only if everything was imported."""
    try:
        done = asyncio.run(_import(settings, source, email))
    except ImportRefusedError as reason:
        print(f"{reason} Nothing was imported.", file=sys.stderr)
    except OSError:
        print(f"{UNREADABLE} Nothing was imported.", file=sys.stderr)
    except SQLAlchemyError:
        # The details are left out: they can hold what was written.
        print(f"{NO_DATABASE} Nothing was imported.", file=sys.stderr)
    else:
        _report(done)
        return 0
    return 1


def main(arguments: list[str]) -> int:
    chosen = split_account(arguments)
    if len(chosen.rest) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    return run(Settings(), Path(chosen.rest[0]), chosen.email)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
