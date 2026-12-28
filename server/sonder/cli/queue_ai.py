"""Queue AI work on every note: `python -m sonder.cli.queue_ai`.

For notes written before a task existed, and to try failed ones again.
"""

import asyncio
import sys
from collections.abc import Collection

from sqlalchemy.exc import SQLAlchemyError

from sonder.accounts.service import Accounts
from sonder.database.service import Database
from sonder.extraction.service import (
    AiQueue,
    NoteTask,
    note_tasks,
)
from sonder.settings import Settings

NO_TASKS = "No AI task exists yet, so there is nothing to queue."
NO_ACCOUNT = "There is no account yet. Create it in the web app."
NO_DATABASE = "The database did not answer. Check that it is running, then try again."


async def _queue(database: Database, tasks: Collection[NoteTask]) -> int | None:
    """The number of notes, or None without an account."""
    try:
        owner = await Accounts(database).owner_id()
        if owner is None:
            return None
        return await AiQueue(database, tasks).queue_all(owner)
    finally:
        await database.close()


def run(settings: Settings, tasks: Collection[NoteTask]) -> int:
    """Returns the exit status: 0 unless the notes could not be looked at."""
    if not tasks:
        print(NO_TASKS)
        return 0
    try:
        count = asyncio.run(_queue(Database(settings.database_url), tasks))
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
    sys.exit(run(Settings(), note_tasks()))
