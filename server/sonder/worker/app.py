"""Builds the job queue and runs the worker."""

from collections.abc import Collection

from procrastinate import App, PsycopgConnector, RetryStrategy

from sonder.accounts.service import Accounts
from sonder.database.service import Database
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
)

# A file that could not be removed is tried again, further apart each time.
REMOVAL_ATTEMPTS = 10


def create_worker_app(settings: Settings, queue: AiQueue) -> App:
    app = App(connector=PsycopgConnector(conninfo=str(settings.database_url)))
    app.task(name=NOTE_SAVED_JOB)(note_saved(queue))
    app.task(name=NOTE_DELETED_JOB)(note_deleted)
    app.task(name=PRIVACY_CHANGED_JOB)(privacy_changed(queue))
    app.task(name=AI_JOB)(ai_job(queue))
    retry = RetryStrategy(max_attempts=REMOVAL_ATTEMPTS, exponential_wait=2)
    app.task(name=IMAGE_REMOVED_JOB, retry=retry)(image_remover(settings.files_dir))
    return app


async def run_worker(
    settings: Settings,
    *,
    wait: bool = True,
    tasks: Collection[NoteTask] | None = None,
    timing: Timing | None = None,
) -> None:
    """Run queued jobs. With wait=False, stop as soon as none is ready."""
    database = Database(settings.database_url)
    if tasks is None:
        tasks = note_tasks(database, settings)
    queue = AiQueue(database, tasks, timing)
    app = create_worker_app(settings, queue)
    try:
        async with app.open_async():
            await queue.resume()
            if owner := await Accounts(database).owner_id():
                await queue.catch_up(owner)
            await app.run_worker_async(wait=wait)
    finally:
        await database.close()
