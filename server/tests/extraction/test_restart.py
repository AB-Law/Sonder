"""Waiting work survives a lost job."""

from collections.abc import Callable

import pytest

from sonder.extraction.service import AI_JOB
from tests.accounts_in_database import OWNER
from tests.extraction.builders import Setup
from tests.extraction.conftest import Work

Run = Callable[[Work], None]


@pytest.mark.integration
def test_a_job_lost_in_a_crash_is_queued_again(run: Run) -> None:
    async def work(setup: Setup) -> None:
        note = await setup.write()
        await setup.queue().note_saved(OWNER, note.note_id)
        await setup.forget_jobs(AI_JOB)

        await setup.work()

        assert setup.task.saved == {note.note_id: [1]}

    run(work)
