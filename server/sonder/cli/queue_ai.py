"""Queue AI work on every note: `python -m sonder.cli.queue_ai`.

For notes written before a task existed, and to try failed ones again.
"""

import asyncio
import sys

from sqlalchemy.exc import SQLAlchemyError

from sonder.accounts.service import Accounts
from sonder.database.service import Database
from sonder.extraction.service import (
    AiQueue,
    note_tasks,
)
from sonder.settings import Settings

NO_ACCOUNT = "There is no account yet. Create it in the web app."
NO_DATABASE = "The database did not answer. Check that it is running, then try again."


async def _queue(settings: Settings) -> int | None:
    """The number of notes, or None without an account."""
    database = Database(settings.database_url)
    try:
        owner = await Accounts(database).owner_id()
        if owner is None:
            return None
        tasks = note_tasks(database, settings)
        return await AiQueue(database, tasks).queue_all(owner)
    finally:
        await database.close()


def run(settings: Settings) -> int:
    """Returns the exit status: 0 unless the notes could not be looked at."""
    try:
        count = asyncio.run(_queue(settings))
    except SQLAlchemyError:
        # The details are left out: they can hold what was written.
        print(NO_DATABASE, file=sys.stderr)
        return 1
    if count is None:
        print(NO_ACCOUNT, file=sys.stderr)
        return 1
    print(f"Looked at {count} notes. The worker does the queued work.")
    return 0


if __name__ == "__main__":
    sys.exit(run(Settings()))
