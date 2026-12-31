"""ASST-6 to ASST-8: asking a typed question, on a real database."""

import logging

import httpx2
import pytest
from pydantic import ValidationError
from sqlalchemy import text

from sonder.ai_gateway.question_service import (
    Answered,
    PrivateTextError,
    QuestionRequest,
    Turn,
)
from sonder.ai_gateway.service import (
    AiGateway,
    CapReachedError,
    ModelFailedError,
    ModelUnavailableError,
    NoAiError,
    Place,
    Prompt,
    Reply,
    StandInProvider,
    UnreadablePassageError,
)
from sonder.notes.service import NotePrivacy, PrivacySetting
from tests.accounts_in_database import OWNER
from tests.ai_gateway.test_gateway import (
    Names,
    Passage,
    Run,
    Setup,
    journal_entry,
    run,
    two_accounts,
    written,
)

__all__ = ["run", "two_accounts"]
pytestmark = pytest.mark.integration

QUESTION = "What did Zanzibar mean to me?"


async def ask(
    setup: Setup,
    place: Place,
    *passages: Passage,
    earlier: tuple[Turn, ...] = (),
    gateway: AiGateway | None = None,
) -> Answered[Names]:
    request = QuestionRequest(
        task="answer_question",
        question=QUESTION,
        passages=passages,
        place=place,
        earlier=earlier,
    )
    return await (gateway or setup.gateway()).ask_question(OWNER, request, Names)


def turn(answered: Answered[Names]) -> Turn:
    return Turn(question="And before?", answer="Asha", built_from=answered.built_from)


def test_asst_6_a_private_paragraph_stops_a_cloud_question(run: Run) -> None:
    async def work(setup: Setup) -> None:
        _, public = await written(setup.database, "A story")
        private = await journal_entry(setup.database, "A secret")

        with pytest.raises(PrivateTextError):
            await ask(setup, Place.CLOUD, public, private)

        assert setup.cloud.received == setup.local.received == []
        assert await setup.gateway().calls(OWNER) == ()

    run(work)


def test_asst_7_an_answer_from_the_journal_never_reaches_the_cloud(run: Run) -> None:
    async def work(setup: Setup) -> None:
        _, public = await written(setup.database, "A story")
        private = await journal_entry(setup.database, "A secret")
        first = await ask(setup, Place.LOCAL, private)
        # The follow-up's own paragraph is public, and so is its answer's text.
        second = await ask(setup, Place.LOCAL, public, earlier=(turn(first),))

        for earlier in ((turn(first), turn(second)), (turn(second),)):
            with pytest.raises(PrivateTextError):
                await ask(setup, Place.CLOUD, public, earlier=earlier)

        assert setup.cloud.received == []
        assert second.built_from == (public, private)
        # The earlier paragraph's words are not sent again.
        assert setup.local.received[-1].texts == ("A story",)

    run(work)


def test_the_question_and_earlier_turns_travel_with_the_paragraphs(run: Run) -> None:
    async def work(setup: Setup) -> None:
        _, passage = await written(setup.database, "A story")
        first = await ask(setup, Place.CLOUD, passage)

        second = await ask(setup, Place.CLOUD, passage, earlier=(turn(first),))

        assert (second.place, second.model) == (Place.CLOUD, "stand-in-cloud")
        assert second.answer.names == ["Asha"]
        sent = setup.cloud.received[-1]
        assert sent.texts == ("A story",)
        assert sent.question == QUESTION
        assert [(t.question, t.answer) for t in sent.earlier] == [
            ("And before?", "Asha")
        ]
        assert QUESTION in sent.message()

    run(work)


def test_a_question_is_answered_only_where_asked(run: Run) -> None:
    async def work(setup: Setup) -> None:
        _, passage = await written(setup.database, "A story")

        local = await ask(setup, Place.LOCAL, passage)

        assert (local.place, local.model) == (Place.LOCAL, "stand-in-local")
        assert setup.cloud.received == []
        for asked, only in ((Place.CLOUD, setup.local), (Place.LOCAL, setup.cloud)):
            other = Place.LOCAL if asked is Place.CLOUD else Place.CLOUD
            with pytest.raises(ModelUnavailableError):
                await ask(setup, asked, passage, gateway=setup.gateway({other: only}))
        assert len(setup.local.received) == 1
        assert setup.cloud.received == []

    run(work)


def test_the_monthly_limit_stops_a_cloud_question(run: Run) -> None:
    async def work(setup: Setup) -> None:
        _, passage = await written(setup.database, "A story")
        async with setup.database.transaction() as session:
            await session.execute(
                text("INSERT INTO ai_setting VALUES (:owner, 'anthropic', '', 1)"),
                {"owner": OWNER},
            )

        with pytest.raises(CapReachedError):
            await ask(setup, Place.CLOUD, passage)

        assert setup.cloud.received == setup.local.received == []

    run(work)


def test_text_marked_no_ai_since_the_answer_stops_a_follow_up(run: Run) -> None:
    async def work(setup: Setup) -> None:
        note, earlier = await written(setup.database, "Once fine")
        _, passage = await written(setup.database, "A story")
        first = await ask(setup, Place.LOCAL, earlier)
        await NotePrivacy(setup.database).choose(
            OWNER, note.note_id, PrivacySetting.NO_AI
        )

        with pytest.raises(NoAiError):
            await ask(setup, Place.LOCAL, passage, earlier=(turn(first),))

        assert len(setup.local.received) == 1

    run(work)


def test_an_earlier_paragraph_that_is_gone_stops_a_follow_up(run: Run) -> None:
    async def work(setup: Setup) -> None:
        note, passage = await written(setup.database, "A story")
        gone = Turn(
            question="And before?",
            answer="Asha",
            built_from=((note.note_id, note.note_id),),
        )

        with pytest.raises(UnreadablePassageError):
            await ask(setup, Place.LOCAL, passage, earlier=(gone,))

        assert setup.local.received == []

    run(work)


class Quoting:
    """Fails, quoting everything it was sent, as a real library might."""

    model = "quoting"
    price = StandInProvider("").price

    async def complete(self, prompt: Prompt) -> Reply:
        raise httpx2.HTTPError(f"cannot send {prompt.message()}")


def test_asst_8_the_question_is_in_no_record_log_or_error(
    run: Run, caplog: pytest.LogCaptureFixture
) -> None:
    async def work(setup: Setup) -> None:
        _, passage = await written(setup.database, "A story")
        quoting = setup.gateway({Place.CLOUD: Quoting()})

        with pytest.raises(ModelFailedError) as failed:
            await ask(setup, Place.CLOUD, passage, gateway=quoting)
        await ask(setup, Place.CLOUD, passage)

        assert "Zanzibar" not in str(failed.value)
        assert failed.value.__suppress_context__
        calls = await setup.gateway().calls(OWNER)
        assert len(calls) == 2
        assert all("Zanzibar" not in call.model_dump_json() for call in calls)

    with caplog.at_level(logging.DEBUG):
        run(work)
    assert "Zanzibar" not in caplog.text


def test_asst_8_a_refused_request_does_not_quote_the_question() -> None:
    with pytest.raises(ValidationError) as refused:
        QuestionRequest(
            task="answer_question",
            question="Zanzibar " * 1_000,
            passages=(),
            place=Place.LOCAL,
        )

    assert "Zanzibar" not in str(refused.value)
    short = Turn.model_construct(question="Zanzibar", answer="Zanzibar")
    assert "Zanzibar" not in repr(short)
    assert "Zanzibar" not in repr(
        Prompt(task="answer_question", texts=(), shape=Names, question="Zanzibar")
    )
