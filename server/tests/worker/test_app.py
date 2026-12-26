import asyncio

import pytest

from sonder.settings import Settings
from sonder.worker.app import run_worker


@pytest.mark.integration
def test_worker_starts_on_a_migrated_database(migrated_database: Settings) -> None:
    # An empty queue: the worker connects, finds nothing to do and stops.
    asyncio.run(asyncio.wait_for(run_worker(migrated_database, wait=False), 30))
