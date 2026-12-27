"""Saves a note in its own process, then dies without any clean-up.

Run as: python -m tests.notes.crash DATABASE_URL POINT NOTE_AS_JSON
"""

import asyncio
import os
import sys
from typing import NoReturn

from pydantic import PostgresDsn
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.database.service import Database, Job, queue_job
from sonder.notes import versions
from sonder.notes.service import NewNote, Notes
from tests.accounts_in_database import OWNER

CRASHED = 70


def crash() -> NoReturn:
    os._exit(CRASHED)


async def crash_before_the_job(_session: AsyncSession, _job: Job) -> None:
    crash()


async def crash_before_the_commit(session: AsyncSession, job: Job) -> None:
    await queue_job(session, job)
    crash()


POINTS = {
    "before-the-job": crash_before_the_job,
    "before-the-commit": crash_before_the_commit,
    "after-the-commit": queue_job,
}


async def main(database_url: str, point: str, note: str) -> None:
    versions.queue_job = POINTS[point]
    notes = Notes(Database(PostgresDsn(database_url)))
    await notes.create(OWNER, NewNote.model_validate_json(note))
    crash()


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:]))
