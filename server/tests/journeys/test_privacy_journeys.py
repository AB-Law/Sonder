"""Journeys that check where your words go, down to what reaches each model."""

import logging
from collections.abc import Callable

import pytest

from sonder.ai_gateway.service import Company, Place
from sonder.notes.service import PrivacySetting
from tests.accounts_in_database import OWNER
from tests.journeys.conftest import Journey
from tests.journeys.copy_of_sonder import Sonder
from tests.journeys.pretend_models import KEYS

pytestmark = pytest.mark.integration

Run = Callable[[Journey], None]

SECRET = "Priya told me about her violin and her debts."


@pytest.mark.parametrize(
    ("company", "host"),
    [(Company.ANTHROPIC, "api.anthropic.com"), (Company.OPENAI, "api.openai.com")],
)
def test_p1_a_journal_page_stays_home_and_an_idea_may_go_out(
    journey: Run, company: Company, host: str
) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.add_key(company)
        day = await sonder.journal(SECRET)
        idea = await sonder.write("An idea about Madurai.")

        await sonder.work()

        assert await sonder.job(day) == "done"
        assert await sonder.job(idea.note_id) == "done"
        assert SECRET in sonder.ollama.model.all_text()
        # Read, then looked through for your views.
        assert sonder.companies.hosts == [host, host]
        assert SECRET not in sonder.companies.model.all_text()

    journey(steps)


def test_p2_a_name_known_from_your_journal_is_compared_at_home(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.add_key()
        await sonder.journal(SECRET)
        await sonder.work()
        await sonder.write("Priya walked on stage with a violin.")

        await sonder.work()

        # The story alone is read in the cloud; the comparison is not.
        cloud = sonder.companies.model
        assert [said.task for said in cloud.received] == ["read_note", "find_views"]
        assert SECRET not in cloud.all_text()
        local = [said.task for said in sonder.ollama.model.received]
        assert "match_name" in local

    journey(steps)


def test_p3_a_no_ai_note_reaches_no_model_even_when_matching(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.add_key()
        hidden = await sonder.write("Priya", "Priya's violin is stolen.")
        await sonder.who_may_read(hidden.note_id, PrivacySetting.NO_AI)
        story = await sonder.write("Priya bought a violin.")

        await sonder.work()

        sent = sonder.ollama.model.all_text() + sonder.companies.model.all_text()
        assert "stolen" not in sent
        assert await sonder.targets(story.note_id) == []
        suggested = await sonder.suggestions(story.note_id)
        assert [s.target_note_id for s in suggested] == [hidden.note_id]

    journey(steps)


def test_p4_with_the_local_model_off_your_journal_waits(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.add_key()
        day = await sonder.journal(SECRET)
        sonder.ollama.model.off = True

        await sonder.work()
        assert await sonder.job(day) == "waiting"
        assert sonder.companies.hosts == []
        assert await sonder.items(day) == []

        sonder.ollama.model.off = False
        await sonder.work()
        assert await sonder.items(day) == ["Priya"]

    journey(steps)


def test_p5_withdrawing_the_cloud_opt_in_takes_effect_at_once(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.add_key()
        day = await sonder.journal(SECRET)
        await sonder.who_may_read(day, PrivacySetting.CLOUD_ALLOWED)
        await sonder.work()
        assert len(sonder.companies.hosts) == 2

        # Queued again by an edit, then withdrawn before the worker runs.
        await sonder.rewrite(day, SECRET + " More.")
        await sonder.who_may_read(day, PrivacySetting.LOCAL_ONLY)
        await sonder.work()

        assert len(sonder.companies.hosts) == 2
        calls = await sonder.calls()
        for task in ("read_note", "find_views"):
            places = [call.place for call in calls if call.task == task]
            assert places == [Place.CLOUD, Place.LOCAL]

    journey(steps)


def test_p6_at_the_spending_cap_reading_carries_on_at_home(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.add_key()
        note = await sonder.write("Priya came round.")
        await sonder.cloud.set_cap(OWNER, 0)

        await sonder.work()

        assert sonder.companies.hosts == []
        assert await sonder.items(note.note_id) == ["Priya"]

    journey(steps)


def test_p7_no_key_and_no_words_in_logs_or_the_record_of_calls(
    journey: Run, caplog: pytest.LogCaptureFixture
) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.add_key()
        await sonder.write("Priya's violin.")
        with caplog.at_level(logging.DEBUG):
            await sonder.work()

        record = " ".join(call.model_dump_json() for call in await sonder.calls())
        for secret in (KEYS[Company.ANTHROPIC], "violin"):
            assert secret not in caplog.text
            assert secret not in record

    journey(steps)


def test_p8_search_by_meaning_is_prepared_at_home_and_never_for_no_ai(
    journey: Run,
) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.add_key()
        hidden = await sonder.write("The violin is stolen.")
        await sonder.who_may_read(hidden.note_id, PrivacySetting.NO_AI)
        await sonder.write("An idea about Madurai.")

        await sonder.work()

        assert sonder.ollama.embedded == ["An idea about Madurai."]
        places = {c.place for c in await sonder.calls() if c.task == "embed_note"}
        assert places == {Place.LOCAL}

    journey(steps)
