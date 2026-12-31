"""The scoring of answers with quotes, with a pretend model."""

import asyncio
import json

import pytest

from evals.asking import (
    AnswerableCase,
    Asking,
    AskingScore,
    QuestionSet,
    asking_report,
    load_questions,
)
from evals.sets import NoteSet, load_set
from evals.throwaway import empty_database, migrate
from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import (
    AccountModels,
    AiGateway,
    Place,
    Prompt,
    Reply,
    StandInProvider,
    Usage,
    Vectors,
)
from sonder.database.service import Database
from sonder.settings import Settings


def test_the_questions_match_the_issue_and_the_sample_notes() -> None:
    questions = load_questions()
    notes = {note.id for note in load_set(NoteSet.SAMPLE).notes}

    assert len(questions.answerable) == 20
    assert len(questions.never_written) == len(questions.needs_every_note) == 10
    assert all(set(case.notes) <= notes for case in questions.answerable)


class Parrot(StandInProvider):
    """Quotes the start of the first paragraph it is sent."""

    async def complete(self, prompt: Prompt) -> Reply:
        quote = " ".join(prompt.texts[0].split()[:4])
        point = {"says": "You did.", "passage": 0, "quote": quote}
        answer = {"needs_every_note": False, "points": [point]}
        return Reply(answer=json.dumps(answer), usage=Usage())


class Pretend(AccountModels):
    def __init__(self, database: Database, settings: Settings) -> None:
        super().__init__(database, settings)
        self._database_used = database
        self._numbers = Numbers()

    async def gateway(self, owner: AccountId) -> AiGateway:
        parrot = {Place.LOCAL: Parrot("parrot")}
        return AiGateway(self._database_used, parrot, self._numbers)


class Numbers:
    """Every text means something else, so only words find paragraphs."""

    model = "numbers"

    def __init__(self) -> None:
        self._count = 0

    async def embed(self, texts: tuple[str, ...]) -> Vectors:
        vectors: list[tuple[float, ...]] = []
        for _ in texts:
            self._count += 1
            vectors.append(tuple(float(i == self._count % 64) for i in range(64)))
        return Vectors(vectors=tuple(vectors), usage=Usage())


@pytest.mark.integration
def test_a_run_is_counted() -> None:
    questions = QuestionSet(
        answerable=(
            AnswerableCase(question="What about ambition?", notes=("idea-03",)),
        ),
        never_written=("What about sailing?",),
        needs_every_note=("What themes keep coming back?",),
    )

    async def work(settings: Settings) -> tuple[AskingScore, ...]:
        database = Database(settings.database_url)
        try:
            asking = Asking(database, Pretend(database, settings))
            return await asking.run(load_set(NoteSet.SAMPLE), questions, runs=1)
        finally:
            await database.close()

    with empty_database() as settings:
        migrate(settings)
        [score] = asyncio.run(work(settings))

    assert (score.quoting, score.nothing, score.refused) == (1, 1, 1)
    assert (score.false_quotes, score.failed, score.wrongly_refused) == (0, 0, 0)
    assert score.passed()
    assert asking_report((score,)).startswith("Run 1: PASS")
