"""HOST-11: one account's AI work does not hold up another's."""

import asyncio
import contextlib
from collections.abc import Iterator
from datetime import timedelta

import pytest
from sqlalchemy import create_engine, text

from sonder.accounts.service import AccountId
from sonder.database.service import Database, sqlalchemy_url
from sonder.extraction.schemas import Store, Timing
from sonder.notes.service import Note, Notes
from sonder.settings import Settings
from sonder.worker.app import run_worker
from tests.accounts_in_database import OTHER, OWNER, add_account
from tests.conftest import empty_database, migrate
from tests.notes.builders import new_note

pytestmark = pytest.mark.integration

AT_ONCE = Timing(pause=timedelta())


class StuckForOne:
    """A task whose model never answers for OWNER, and at once for anyone else."""

    name = "stuck_for_one"

    def __init__(self) -> None:
        self.started: list[AccountId] = []
        self.other_was_read = asyncio.Event()
        # Set at the end, so the worker can finish its job and stop.
        self.release = asyncio.Event()

    async def read(self, owner: AccountId, note: Note) -> Store:
        self.started.append(owner)
        if owner == OWNER:
            await self.release.wait()
        self.other_was_read.set()
        return _keep_nothing


async def _keep_nothing(_session: object) -> None:
    return None


@pytest.fixture
def settings() -> Iterator[Settings]:
    with empty_database() as made:
        migrate(made)
        add_account(made, OWNER)
        add_account(made, OTHER)
        yield made


async def _write(settings: Settings, owner: AccountId, count: int) -> None:
    database = Database(settings.database_url)
    notes = Notes(database)
    for _ in range(count):
        await notes.create(owner, new_note())
    await database.close()


async def _until_read(settings: Settings, task: StuckForOne) -> list[AccountId]:
    """Runs the worker until the other account's note was read, then stops it."""
    worker = run_worker(settings, tasks=[task], timing=AT_ONCE)
    running = asyncio.create_task(worker)
    try:
        await asyncio.wait_for(task.other_was_read.wait(), 30)
        started = list(task.started)
    finally:
        task.release.set()
        running.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await running
    return started


def test_a_long_line_of_one_accounts_work_holds_up_no_other(
    settings: Settings,
) -> None:
    async def run() -> list[AccountId]:
        await _write(settings, OWNER, 30)
        await _write(settings, OTHER, 1)
        return await _until_read(settings, StuckForOne())

    started = asyncio.run(run())

    # One of the first account's jobs was running, and never more than one.
    assert started.count(OWNER) == 1
    assert OTHER in started


def test_a_job_that_a_stopped_worker_left_does_not_block_its_account(
    settings: Settings,
) -> None:
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO procrastinate_jobs (queue_name, task_name, lock, "
                "args, status) VALUES ('default', 'gone', :lock, '{}', 'doing')"
            ),
            {"lock": f"account:{int(OTHER)}"},
        )
    engine.dispose()

    async def run() -> None:
        await _write(settings, OTHER, 1)
        await _until_read(settings, StuckForOne())

    asyncio.run(run())
