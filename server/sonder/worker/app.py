"""Builds the job queue and runs the worker."""

from collections.abc import Collection

import httpx2
from procrastinate import App, PsycopgConnector, RetryStrategy

from sonder.accounts.service import Accounts
from sonder.ai_gateway.service import AccountModels
from sonder.database.service import Database
from sonder.extraction.rebuild_service import REBUILD_JOB, Rebuilds, RebuildSteps
from sonder.extraction.service import (
    AI_JOB,
    AiQueue,
    NoteTask,
    Timing,
    note_tasks,
)
from sonder.library.service import IMAGE_REMOVED_JOB
from sonder.notes.service import (
    NOTE_DELETED_JOB,
    NOTE_SAVED_JOB,
    PRIVACY_CHANGED_JOB,
)
from sonder.settings import Settings
from sonder.worker.jobs import (
    ai_job,
    image_remover,
    note_deleted,
    note_saved,
    privacy_changed,
    rebuild_step,
)

# A file that could not be removed is tried again, further apart each time.
REMOVAL_ATTEMPTS = 10


def create_worker_app(settings: Settings, queue: AiQueue, steps: RebuildSteps) -> App:
    app = App(connector=PsycopgConnector(conninfo=str(settings.database_url)))
    app.task(name=NOTE_SAVED_JOB)(note_saved(queue))
    app.task(name=NOTE_DELETED_JOB)(note_deleted)
    app.task(name=PRIVACY_CHANGED_JOB)(privacy_changed(queue))
    app.task(name=AI_JOB)(ai_job(queue))
    app.task(name=REBUILD_JOB)(rebuild_step(steps))
    retry = RetryStrategy(max_attempts=REMOVAL_ATTEMPTS, exponential_wait=2)
    app.task(name=IMAGE_REMOVED_JOB, retry=retry)(image_remover(settings.files_dir))
    return app


async def run_worker(
    settings: Settings,
    *,
    wait: bool = True,
    tasks: Collection[NoteTask] | None = None,
    timing: Timing | None = None,
    transport: httpx2.AsyncBaseTransport | None = None,
) -> None:
    """Run queued jobs. With wait=False, stop as soon as none is ready.

    The transport is for tests, which talk to pretend models.
    """
    database = Database(settings.database_url)
    if tasks is None:
        tasks = note_tasks(database, settings, transport)
    queue = AiQueue(database, tasks, timing)
    models = AccountModels(database, settings, transport)
    app = create_worker_app(settings, queue, RebuildSteps(database, models))
    try:
        async with app.open_async():
            await queue.resume()
            await Rebuilds(database, models).resume()
            for owner in await Accounts(database).owner_ids():
                await queue.catch_up(owner)
            await app.run_worker_async(wait=wait)
    finally:
        await database.close()
