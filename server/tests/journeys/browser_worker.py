"""The real worker with a pretend model, for the browser tests' own database.

`web/e2e/ai-links.spec.ts` runs this once it has written its notes, in place of
the worker and Ollama that a real copy would have running.
"""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import PostgresDsn

from sonder.database.service import Database, sqlalchemy_url
from sonder.extraction.service import note_tasks
from sonder.settings import Settings
from sonder.worker.app import run_worker
from tests.e2e_api import DATABASE
from tests.extraction.builders import AT_ONCE
from tests.journeys.pretend_models import (
    PretendCompanies,
    PretendOllama,
    one_connection,
)


async def read_what_was_saved(files: Path) -> None:
    server = sqlalchemy_url(Settings().database_url)
    url = server.set(drivername="postgresql", database=DATABASE)
    settings = Settings(
        database_url=PostgresDsn(url.render_as_string(hide_password=False)),
        files_dir=files,
        secret_file=files / "ai-keys.key",
    )
    database = Database(settings.database_url)
    connection = one_connection(PretendOllama(), PretendCompanies())
    try:
        tasks = note_tasks(database, settings, connection)
        await run_worker(settings, wait=False, tasks=tasks, timing=AT_ONCE)
    finally:
        await database.close()


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        asyncio.run(read_what_was_saved(Path(folder)))
