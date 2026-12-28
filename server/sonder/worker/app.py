"""Builds the job queue and runs the worker."""

from procrastinate import App, PsycopgConnector, RetryStrategy

from sonder.library.service import IMAGE_REMOVED_JOB
from sonder.notes.service import (
    NOTE_DELETED_JOB,
    NOTE_SAVED_JOB,
    PRIVACY_CHANGED_JOB,
)
from sonder.settings import Settings
from sonder.worker.jobs import (
    image_remover,
    note_deleted,
    note_saved,
    privacy_changed,
)

# A file that could not be removed is tried again, further apart each time.
REMOVAL_ATTEMPTS = 10


def create_worker_app(settings: Settings) -> App:
    app = App(connector=PsycopgConnector(conninfo=str(settings.database_url)))
    app.task(name=NOTE_SAVED_JOB)(note_saved)
    app.task(name=NOTE_DELETED_JOB)(note_deleted)
    app.task(name=PRIVACY_CHANGED_JOB)(privacy_changed)
    retry = RetryStrategy(max_attempts=REMOVAL_ATTEMPTS, exponential_wait=2)
    app.task(name=IMAGE_REMOVED_JOB, retry=retry)(image_remover(settings.files_dir))
    return app


async def run_worker(settings: Settings, *, wait: bool = True) -> None:
    """Run queued jobs. With wait=False, stop as soon as the queue is empty."""
    app = create_worker_app(settings)
    async with app.open_async():
        await app.run_worker_async(wait=wait)
