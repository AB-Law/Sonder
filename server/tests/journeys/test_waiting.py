"""Journeys through the queue: what happens between saving and reading."""

from collections.abc import Callable

import pytest
from sqlalchemy import text

from sonder.extraction.service import AiQueue, note_tasks
from tests.accounts_in_database import OWNER
from tests.journeys.conftest import Journey
from tests.journeys.copy_of_sonder import Sonder
from tests.journeys.pretend_models import Received

pytestmark = pytest.mark.integration

Run = Callable[[Journey], None]


def _readings(sonder: Sonder) -> list[Received]:
    return [said for said in sonder.ollama.model.received if said.task == "read_note"]


def test_q1_saving_calls_no_model(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.write("Priya came round.")

        assert sonder.ollama.model.received == []

    journey(steps)


def test_q2_several_saves_give_one_reading_of_the_last_words(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        note = await sonder.write("Priya")
        await sonder.rewrite(note.note_id, "Priya came")
        await sonder.rewrite(note.note_id, "Priya came round to Leeds.")

        await sonder.work()

        (reading,) = _readings(sonder)
        assert reading.passages == ("Priya came round to Leeds.",)

    journey(steps)


def test_q3_with_every_ai_off_the_work_waits_and_is_not_a_failure(
    journey: Run,
) -> None:
    async def steps(sonder: Sonder) -> None:
        sonder.ollama.model.off = True
        note = await sonder.write("Priya came round.")
        await sonder.work()
        assert await sonder.job(note.note_id) == "waiting"

        sonder.ollama.model.off = False
        # Starting the worker again wakes what was waiting.
        await sonder.work()

        assert await sonder.items(note.note_id) == ["Priya"]

    journey(steps)


def test_q4_a_job_lost_in_a_crash_is_read_once_after_restarting(
    journey: Run,
) -> None:
    async def steps(sonder: Sonder) -> None:
        note = await sonder.write("Priya came round.")
        tasks = note_tasks(sonder.database, sonder.settings, sonder.transport)
        await AiQueue(sonder.database, tasks).note_saved(OWNER, note.note_id)
        async with sonder.database.transaction() as session:
            await session.execute(text("TRUNCATE procrastinate_jobs CASCADE"))
        assert await sonder.job(note.note_id) == "waiting"

        await sonder.work()

        assert await sonder.items(note.note_id) == ["Priya"]
        assert len(_readings(sonder)) == 1

    journey(steps)
