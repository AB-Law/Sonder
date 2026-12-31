"""Queue AI work on every note: `python -m sonder.cli.queue_ai`.

With several accounts, add `--account <email>`.

For notes written before a task existed, and to try failed ones again.
"""

import asyncio
import sys

from sqlalchemy.exc import SQLAlchemyError

from sonder.accounts.service import Accounts
from sonder.cli.account_choice import (
    NoSuchChoiceError,
    account_line,
    chosen_account,
    split_account,
)
from sonder.database.service import Database
from sonder.extraction.service import (
    AiQueue,
    note_tasks,
)
from sonder.settings import Settings

USAGE = "This command only takes --account <email>."
NO_DATABASE = "The database did not answer. Check that it is running, then try again."


async def _queue(settings: Settings, email: str | None) -> int:
    """The number of notes of the chosen account."""
    database = Database(settings.database_url)
    try:
        account = await chosen_account(Accounts(database), email)
        print(account_line(account))
        tasks = note_tasks(database, settings)
        return await AiQueue(database, tasks).queue_all(account.id)
    finally:
        await database.close()


def run(settings: Settings, email: str | None = None) -> int:
    """Returns the exit status: 0 unless the notes could not be looked at."""
    try:
        count = asyncio.run(_queue(settings, email))
    except NoSuchChoiceError as reason:
        print(reason, file=sys.stderr)
        return 1
    except SQLAlchemyError:
        # The details are left out: they can hold what was written.
        print(NO_DATABASE, file=sys.stderr)
        return 1
    print(f"Looked at {count} notes. The worker does the queued work.")
    return 0


def main(arguments: list[str]) -> int:
    chosen = split_account(arguments)
    if chosen.rest:
        print(USAGE, file=sys.stderr)
        return 2
    return run(Settings(), chosen.email)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
