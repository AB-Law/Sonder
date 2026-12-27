"""Builds the job queue and runs the worker."""

from procrastinate import App, PsycopgConnector

from sonder.notes.service import NOTE_SAVED_JOB
from sonder.settings import Settings
from sonder.worker.jobs import note_saved


def create_worker_app(settings: Settings) -> App:
    app = App(connector=PsycopgConnector(conninfo=str(settings.database_url)))
    app.task(name=NOTE_SAVED_JOB)(note_saved)
    return app


async def run_worker(settings: Settings, *, wait: bool = True) -> None:
    """Run queued jobs. With wait=False, stop as soon as the queue is empty."""
    app = create_worker_app(settings)
    async with app.open_async():
        await app.run_worker_async(wait=wait)
