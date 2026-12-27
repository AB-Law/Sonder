"""The job that goes with each new text, on a real database."""

import asyncio
import subprocess
import sys
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.database.service import Database, Job, queue_job
from sonder.notes import versions
from sonder.notes.service import NOTE_SAVED_JOB, NewNote, NoteNotFoundError, Notes
from sonder.settings import Settings
from sonder.worker.app import run_worker
from tests.accounts_in_database import OWNER
from tests.notes.builders import Run, change, new_note
from tests.notes.crash import CRASHED

pytestmark = pytest.mark.integration

SERVER = Path(__file__).resolve().parents[2]


class Broken(Exception):
    pass


async def queued(database: Database, note_id: UUID) -> list[tuple[str, str]]:
    """The version and status of every job queued for a note, oldest first."""
    query = text(
        "SELECT args->>'version_id', status::text FROM procrastinate_jobs "
        "WHERE task_name = :task AND args->>'note_id' = :note ORDER BY id"
    )
    values = {"task": NOTE_SAVED_JOB, "note": str(note_id)}
    async with database.transaction() as session:
        rows = await session.execute(query, values)
        return [(str(version), str(status)) for version, status in rows]


def test_each_new_text_queues_one_job(run: Run) -> None:
    new = new_note((uuid4(), "start"))

    async def work(notes: Notes, database: Database) -> None:
        first = await notes.create(OWNER, new)
        edit = change(first, (uuid4(), "edited"))
        await notes.save(OWNER, edit)
        # The same requests sent again store nothing, so they announce nothing.
        await notes.create(OWNER, new)
        await notes.save(OWNER, edit)

        assert await queued(database, new.note_id) == [
            (str(first.id), "todo"),
            (str(edit.version_id), "todo"),
        ]

    run(work)


async def fail_instead(_session: AsyncSession, _job: Job) -> None:
    raise Broken


async def fail_afterwards(session: AsyncSession, job: Job) -> None:
    await queue_job(session, job)
    raise Broken


@pytest.mark.parametrize("failing", [fail_instead, fail_afterwards])
def test_a_failure_between_the_save_and_the_job_leaves_neither(
    run: Run,
    monkeypatch: pytest.MonkeyPatch,
    failing: object,
) -> None:
    new = new_note((uuid4(), "start"))

    async def work(notes: Notes, database: Database) -> None:
        monkeypatch.setattr(versions, "queue_job", failing)
        with pytest.raises(Broken):
            await notes.create(OWNER, new)

        with pytest.raises(NoteNotFoundError):
            await notes.latest(OWNER, new.note_id)
        assert await queued(database, new.note_id) == []

    run(work)


def crash_while_saving(settings: Settings, point: str, new: NewNote) -> int:
    command = [sys.executable, "-m", "tests.notes.crash"]
    arguments = [str(settings.database_url), point, new.model_dump_json()]
    finished = subprocess.run(  # noqa: S603 - our own script and test data
        command + arguments, cwd=SERVER, timeout=60, check=False
    )
    return finished.returncode


@pytest.mark.parametrize(
    ("point", "kept"),
    [("before-the-job", 0), ("before-the-commit", 0), ("after-the-commit", 1)],
)
def test_save_6_a_crash_leaves_both_the_text_and_its_job_or_neither(
    run: Run, migrated_database: Settings, point: str, kept: int
) -> None:
    new = new_note((uuid4(), "start"))

    assert crash_while_saving(migrated_database, point, new) == CRASHED

    async def work(notes: Notes, database: Database) -> None:
        assert len(await queued(database, new.note_id)) == kept
        if kept:
            assert (await notes.latest(OWNER, new.note_id)).version.id == new.version_id
        else:
            with pytest.raises(NoteNotFoundError):
                await notes.latest(OWNER, new.note_id)

    run(work)


def test_the_worker_runs_the_job(run: Run, migrated_database: Settings) -> None:
    new = new_note((uuid4(), "start"))

    async def create(notes: Notes, _database: Database) -> None:
        await notes.create(OWNER, new)

    async def check(_notes: Notes, database: Database) -> None:
        jobs = await queued(database, new.note_id)
        assert jobs == [(str(new.version_id), "succeeded")]

    run(create)
    asyncio.run(asyncio.wait_for(run_worker(migrated_database, wait=False), 30))
    run(check)
