"""Builds the job queue and runs the worker."""

from collections.abc import Collection
from datetime import UTC, datetime

import httpx2
from procrastinate import App, PsycopgConnector, RetryStrategy
from procrastinate.jobs import Status

from sonder.accounts.service import Accounts
from sonder.ai_gateway.service import SEARCH_CHANGED_JOB
from sonder.database.service import Database
from sonder.extraction.rebuild_service import REBUILD_JOB, Rebuilds, RebuildSteps
from sonder.extraction.service import (
    AI_JOB,
    AiQueue,
    NoteTask,
    Timing,
    note_tasks,
)
from sonder.library.account_deletion_service import ACCOUNT_REMOVED_JOB
from sonder.library.folder_import_service import FOLDER_IMPORT_JOB, FolderImports
from sonder.library.service import IMAGE_REMOVED_JOB
from sonder.notes.service import (
    NOTE_DELETED_JOB,
    NOTE_SAVED_JOB,
    PRIVACY_CHANGED_JOB,
)
from sonder.settings import Settings
from sonder.spaces.about_service import models_knowing_spaces
from sonder.worker.jobs import (
    account_remover,
    ai_job,
    folder_importer,
    image_remover,
    note_deleted,
    note_saved,
    privacy_changed,
    rebuild_step,
    search_changed,
)

# A file that could not be removed is tried again, further apart each time.
REMOVAL_ATTEMPTS = 10

# Jobs that run side by side. An account has one slow job at a time, so this is
# how many accounts can be served before one has to wait for another.
JOB_SLOTS = 8


def create_worker_app(
    settings: Settings, queue: AiQueue, steps: RebuildSteps, imports: FolderImports
) -> App:
    app = App(connector=PsycopgConnector(conninfo=str(settings.database_url)))
    app.task(name=NOTE_SAVED_JOB)(note_saved(queue))
    app.task(name=NOTE_DELETED_JOB)(note_deleted)
    app.task(name=PRIVACY_CHANGED_JOB)(privacy_changed(queue))
    app.task(name=AI_JOB)(ai_job(queue))
    app.task(name=SEARCH_CHANGED_JOB)(search_changed(queue))
    app.task(name=REBUILD_JOB)(rebuild_step(steps))
    app.task(name=FOLDER_IMPORT_JOB)(folder_importer(imports))
    retry = RetryStrategy(max_attempts=REMOVAL_ATTEMPTS, exponential_wait=2)
    app.task(name=IMAGE_REMOVED_JOB, retry=retry)(image_remover(settings.files_dir))
    files_removal = account_remover(settings.files_dir)
    app.task(name=ACCOUNT_REMOVED_JOB, retry=retry)(files_removal)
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
    models = models_knowing_spaces(database, settings, transport)
    imports = FolderImports(database, settings.files_dir)
    steps = RebuildSteps(database, models)
    app = create_worker_app(settings, queue, steps, imports)
    try:
        async with app.open_async():
            await _release_abandoned(app)
            await queue.resume()
            await Rebuilds(database, models).resume()
            for owner in await Accounts(database).owner_ids():
                await queue.catch_up(owner)
                await imports.resume(owner)
            # Without waiting, a worker stops as soon as it finds nothing free,
            # which would leave the jobs behind a lock. So it takes one at a time.
            slots = JOB_SLOTS if wait else 1
            await app.run_worker_async(wait=wait, concurrency=slots)
    finally:
        await database.close()


async def _release_abandoned(app: App) -> None:
    """Queue again what a stopped worker was doing, which still holds its lock.

    There is one worker, so as it starts no job is really running.
    """
    for job in await app.job_manager.list_jobs_async(status=Status.DOING.value):
        if job.id is not None:
            await app.job_manager.retry_job_by_id_async(job.id, datetime.now(UTC))
