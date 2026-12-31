"""The real worker with a pretend model, for the browser tests' own database.

The AI journeys in `web/e2e` run this once they have written their notes, or
asked for everything to be read again, in place of the worker and Ollama.
"""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import PostgresDsn

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from sonder.worker.app import run_worker
from tests.e2e_api import DATABASE, FILES
from tests.extraction.builders import AT_ONCE
from tests.journeys.pretend_models import (
    PretendCompanies,
    PretendOllama,
    one_connection,
)


async def read_what_was_saved(keys: Path) -> None:
    server = sqlalchemy_url(Settings().database_url)
    url = server.set(drivername="postgresql", database=DATABASE)
    settings = Settings(
        database_url=PostgresDsn(url.render_as_string(hide_password=False)),
        files_dir=FILES,
        secret_file=keys / "ai-keys.key",
    )
    connection = one_connection(PretendOllama(), PretendCompanies())
    await run_worker(settings, wait=False, timing=AT_ONCE, transport=connection)


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        asyncio.run(read_what_was_saved(Path(folder)))
