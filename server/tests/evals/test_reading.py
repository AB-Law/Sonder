"""The sample notes go through the same reading as your own."""

import asyncio

import pytest

from evals.dataset import load
from evals.reading import read_samples
from evals.schemas import Answers, SampleSet
from evals.scoring import score
from sonder.ai_gateway.service import Embedder, StandInEmbedder, StandInProvider
from sonder.database.service import Database
from sonder.settings import Settings
from tests.conftest import empty_database, migrate

pytestmark = pytest.mark.integration


def answers_of(
    samples: SampleSet, answer: str, embedder: Embedder | None = None
) -> Answers:
    with empty_database() as settings:
        migrate(settings)

        async def main(database_settings: Settings) -> Answers:
            database = Database(database_settings.database_url)
            try:
                model = StandInProvider("stand-in", answer)
                return await read_samples(database, model, samples, embedder)
            finally:
                await database.close()

        return asyncio.run(main(settings))


def test_every_sample_note_gets_an_answer_that_can_be_scored() -> None:
    samples = load()
    answer = (
        '{"items": [{"type": "person", "name": "Sam", "quote": "Sam"}], "links": []}'
    )

    answers = answers_of(samples, answer)

    assert [note.note_id for note in answers.notes] == [n.id for n in samples.notes]
    assert any(note.items for note in answers.notes)
    score(samples, answers)


def test_a_model_that_cannot_answer_has_found_nothing() -> None:
    samples = load()
    few = SampleSet(notes=samples.notes[:2], related=())

    answers = answers_of(few, "not JSON")

    assert [note.items for note in answers.notes] == [(), ()]


def test_conn_1_related_notes_are_answered_and_can_be_scored() -> None:
    samples = load()
    connected = (
        '{"connected": true, "reason": "Both.", '
        '"first_quote": "the", "second_quote": "the"}'
    )

    answers = answers_of(samples, connected, StandInEmbedder())

    assert answers.related
    assert score(samples, answers).related.found + score(
        samples, answers
    ).related.wrong == len(answers.related)
