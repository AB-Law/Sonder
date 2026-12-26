"""Start the worker with `python -m sonder.worker`."""

import asyncio
import logging

from sonder.settings import Settings
from sonder.worker.app import run_worker

logging.basicConfig(level=logging.INFO)
asyncio.run(run_worker(Settings()))
