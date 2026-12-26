"""Builds the job queue and runs the worker."""

from procrastinate import App, PsycopgConnector

from sonder.settings import Settings


def create_worker_app(settings: Settings) -> App:
    return App(connector=PsycopgConnector(conninfo=str(settings.database_url)))


async def run_worker(settings: Settings, *, wait: bool = True) -> None:
    """Run queued jobs. With wait=False, stop as soon as the queue is empty."""
    app = create_worker_app(settings)
    async with app.open_async():
        await app.run_worker_async(wait=wait)
