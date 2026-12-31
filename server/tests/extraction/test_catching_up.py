"""As it starts, the worker catches up every account's AI work."""

from uuid import uuid4

import pytest

from sonder.notes.service import NOTE_SAVED_JOB, Notes
from sonder.search.service import Meanings
from tests.accounts_in_database import OTHER, OWNER
from tests.extraction.builders import Setup
from tests.extraction.test_embedding import Copy, Run
from tests.notes.builders import new_note

pytestmark = pytest.mark.integration


def test_host_4_waiting_ai_work_is_done_for_both_accounts(run: Run) -> None:
    async def work(setup: Setup) -> None:
        copy = Copy(setup)
        notes = Notes(setup.database)
        mine, theirs = (new_note((uuid4(), "rain")) for _ in range(2))
        await notes.create(OWNER, mine)
        await notes.create(OTHER, theirs)
        # Nothing is queued for them: only catching up can find them.
        await setup.forget_jobs(NOTE_SAVED_JOB)

        await copy.work()

        meanings = Meanings(setup.database)
        assert await meanings.of_note(OWNER, mine.note_id)
        assert await meanings.of_note(OTHER, theirs.note_id)

    run(work)
