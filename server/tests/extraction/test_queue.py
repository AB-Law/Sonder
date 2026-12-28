"""When AI jobs run, how often, and what happens to their results."""

import asyncio
from collections.abc import Callable
from datetime import timedelta
from uuid import uuid4

import pytest

from sonder.ai_gateway.service import Prompt, Reply, StandInProvider
from sonder.extraction.service import Timing
from sonder.library.service import NoteDeletion
from sonder.notes.service import NOTE_SAVED_JOB, Notes
from tests.accounts_in_database import OTHER, OWNER
from tests.extraction.builders import AT_ONCE, NOW, Setup
from tests.extraction.conftest import Work
from tests.notes.builders import change

pytestmark = pytest.mark.integration

Run = Callable[[Work], None]


def test_one_sitting_of_writing_gives_one_job(run: Run) -> None:
    async def work(setup: Setup) -> None:
        note = await setup.write()
        notes = Notes(setup.database)
        latest = await notes.latest(OWNER, note.note_id)
        for words in ("Asha came", "Asha came round today"):
            saved = await notes.save(OWNER, change(latest.version, (uuid4(), words)))
            latest = await notes.latest(OWNER, saved.version.note_id)

        await setup.work()

        assert setup.task.saved == {note.note_id: [3]}
        assert len(setup.task.local.received + setup.task.cloud.received) == 1

    run(work)


def test_a_job_waits_for_a_pause_and_each_save_restarts_it(run: Run) -> None:
    async def work(setup: Setup) -> None:
        note = await setup.write()
        queue = setup.queue(Timing())
        await queue.note_saved(OWNER, note.note_id)
        first = await setup.key(note.note_id)
        notes = Notes(setup.database)
        latest = await notes.latest(OWNER, note.note_id)
        await notes.save(OWNER, change(latest.version, (uuid4(), "More")))
        await queue.note_saved(OWNER, note.note_id)

        assert all(100 < wait <= 120 for wait in await setup.seconds_until_due())
        await queue.run(first)
        assert setup.task.saved == {}

    run(work)


def test_extr_3_a_result_for_an_old_version_is_dropped(run: Run) -> None:
    async def work(setup: Setup) -> None:
        note = await setup.write()
        notes = Notes(setup.database)

        async def edit() -> None:
            latest = await notes.latest(OWNER, note.note_id)
            await notes.save(OWNER, change(latest.version, (uuid4(), "Changed")))

        setup.task.meanwhile = edit
        await setup.work()

        assert setup.task.saved == {note.note_id: [2]}

    run(work)


def test_extr_4_the_same_job_run_twice_saves_once(run: Run) -> None:
    async def work(setup: Setup) -> None:
        first, second = await setup.write(), await setup.write()
        queue = setup.queue()
        for note in (first, second):
            await queue.note_saved(OWNER, note.note_id)

        key = await setup.key(first.note_id)
        await queue.run(key)
        await queue.run(key)
        together = await setup.key(second.note_id)
        await asyncio.gather(queue.run(together), queue.run(together))

        assert setup.task.saved == {first.note_id: [1], second.note_id: [1]}

    run(work)


class BrokenModel(StandInProvider):
    async def complete(self, prompt: Prompt) -> Reply:
        raise RuntimeError(f"could not read: {prompt.texts}")


def test_a_failing_job_is_retried_then_listed_without_any_text(run: Run) -> None:
    async def work(setup: Setup) -> None:
        setup.task.local = setup.task.cloud = BrokenModel("broken", "")
        note = await setup.write("A secret")

        await setup.work()

        [failure] = await setup.queue().failed(OWNER)
        assert (failure.note_id, failure.task) == (note.note_id, "find_people")
        assert failure.failure == "ModelFailedError"
        # The first try and two more.
        assert len(await setup.queue_calls()) == 3
        assert await setup.queue().failed(OTHER) == ()

        setup.task.cloud = StandInProvider("cloud", '{"names": []}')
        await setup.queue().queue_all(OWNER)
        await setup.work()
        assert setup.task.saved == {note.note_id: [1]}
        assert await setup.queue().failed(OWNER) == ()

    run(work)


def test_each_retry_waits_longer(run: Run) -> None:
    async def work(setup: Setup) -> None:
        setup.task.local = setup.task.cloud = BrokenModel("broken", "")
        note = await setup.write()
        queue = setup.queue(Timing(pause=NOW))
        await queue.note_saved(OWNER, note.note_id)

        waits: list[float] = []
        for _ in range(4):
            await queue.run(await setup.key(note.note_id))
            waits.append((await setup.seconds_until_due())[-1])
        await queue.run(await setup.key(note.note_id))

        assert [round(wait / 60) for wait in waits] == [1, 5, 30, 120]
        assert await setup.status(note.note_id) == "failed"

    run(work)


def test_a_model_that_is_off_is_waited_for_and_is_not_a_failure(run: Run) -> None:
    async def work(setup: Setup) -> None:
        note = await setup.write()
        await setup.queue().privacy_changed(OWNER, note.note_id)
        await setup.choose(note.note_id, "local_only")
        setup.task.local_is_off = True
        away = Timing(pause=NOW, model_off=timedelta(hours=1), retries=())

        for _ in range(3):
            await setup.queue(away).run(await setup.key(note.note_id))

        assert await setup.status(note.note_id) == "waiting"
        assert setup.task.cloud.received == []
        setup.task.local_is_off = False
        # A restarted worker takes up what was waiting.
        await setup.work()
        assert setup.task.saved == {note.note_id: [1]}

    run(work)


def test_priv_5_withdrawing_the_opt_in_keeps_queued_text_from_the_cloud(
    run: Run,
) -> None:
    async def work(setup: Setup) -> None:
        note = await setup.journal_page("A hard day")
        await setup.choose(note, "cloud_allowed")
        await setup.queue().note_saved(OWNER, note)
        await setup.choose(note, "default")

        await setup.work()

        assert setup.task.cloud.received == []
        assert [p.texts for p in setup.task.local.received] == [("A hard day",)]

    run(work)


def test_priv_5_marking_no_ai_cancels_the_queued_job_until_undone(run: Run) -> None:
    async def work(setup: Setup) -> None:
        note = await setup.write()
        await setup.queue().note_saved(OWNER, note.note_id)
        await setup.choose(note.note_id, "no_ai")

        await setup.work()

        assert await setup.status(note.note_id) == "cancelled"
        assert setup.task.local.received == setup.task.cloud.received == []
        await setup.choose(note.note_id, "default")
        await setup.work()
        assert setup.task.saved == {note.note_id: [1]}

    run(work)


def test_a_result_is_dropped_if_no_ai_was_chosen_while_it_ran(run: Run) -> None:
    async def work(setup: Setup) -> None:
        note = await setup.write()

        async def forbid() -> None:
            await setup.choose(note.note_id, "no_ai")

        setup.task.meanwhile = forbid
        await setup.work()

        assert setup.task.saved == {}
        assert await setup.status(note.note_id) == "cancelled"

    run(work)


def test_every_existing_note_can_be_queued_once(run: Run) -> None:
    async def work(setup: Setup) -> None:
        first, second = await setup.write(), await setup.write()
        # As if saved before any task existed: the save jobs are finished.
        await setup.forget_jobs(NOTE_SAVED_JOB)

        assert await setup.queue().queue_all(OTHER) == 0
        assert await setup.queue().queue_all(OWNER) == 2
        await setup.work()
        await setup.queue().queue_all(OWNER)
        await setup.work()

        assert setup.task.saved == {first.note_id: [1], second.note_id: [1]}

    run(work)


def test_another_account_cannot_run_or_queue_my_jobs(run: Run) -> None:
    async def work(setup: Setup) -> None:
        note = await setup.write()
        await setup.queue().note_saved(OTHER, note.note_id)
        assert await setup.status(note.note_id) is None

        await setup.queue().note_saved(OWNER, note.note_id)
        mine = await setup.key(note.note_id)
        await setup.queue().run(mine.model_copy(update={"owner": OTHER}))

        assert setup.task.saved == {}
        assert await setup.status(note.note_id) == "waiting"

    run(work)


def test_deleting_a_note_removes_its_jobs(run: Run) -> None:
    async def work(setup: Setup) -> None:
        note = await setup.write()
        await setup.queue().note_saved(OWNER, note.note_id)
        key = await setup.key(note.note_id)

        await NoteDeletion(setup.database).delete(OWNER, note.note_id)
        await setup.queue(AT_ONCE).run(key)

        assert await setup.status(note.note_id) is None
        assert setup.task.saved == {}

    run(work)
