"""The experiments that read notes, with pretend models."""

import asyncio
from collections.abc import Awaitable, Callable

import pytest

from evals.known_names import read_knowing
from evals.schemas import Note, NoteKind, SampleSet
from evals.shortlist import compared, ranked_notes
from sonder.ai_gateway.service import StandInEmbedder, StandInProvider
from sonder.database.service import Database
from tests.conftest import empty_database, migrate

pytestmark = pytest.mark.integration

SAMPLES = SampleSet(
    notes=tuple(
        Note(id=name, kind=NoteKind.JOURNAL, text="Sam walked to the old harbour.")
        for name in "abc"
    ),
    related=(("a", "b"),),
)


def run[Result](work: Callable[[Database], Awaitable[Result]]) -> Result:
    with empty_database() as settings:
        migrate(settings)

        async def main() -> Result:
            database = Database(settings.database_url)
            try:
                return await work(database)
            finally:
                await database.close()

        return asyncio.run(main())


def test_a_known_person_keeps_the_number_the_model_gives() -> None:
    model = StandInProvider(
        "stand-in",
        '{"items": [{"type": "person", "name": "Sam", "quote": "Sam",'
        ' "same_as": 1}], "links": []}',
    )

    answers = run(lambda database: read_knowing(database, model, SAMPLES))

    assert [[i.entity for i in n.items] for n in answers.notes] == [["1"]] * 3


def test_an_answer_that_cannot_be_read_has_found_nothing() -> None:
    model = StandInProvider("stand-in", "not JSON")

    answers = run(lambda database: read_knowing(database, model, SAMPLES))

    assert [note.items for note in answers.notes] == [(), (), ()]


def test_notes_are_ranked_and_compared_without_being_read() -> None:
    embedder = StandInEmbedder()
    ranked = run(lambda database: ranked_notes(database, embedder, SAMPLES))
    assert {name for name, _ in ranked["a"]} == {"b", "c"}

    yes = StandInProvider(
        "stand-in",
        '{"connected": true, "reason": "Both.", "first_quote": "Sam",'
        ' "second_quote": "Sam"}',
    )
    pairs = run(lambda database: compared(database, yes, embedder, SAMPLES))
    assert {frozenset(pair) for pair in pairs} == {
        frozenset("ab"),
        frozenset("ac"),
        frozenset("bc"),
    }
    assert all(pair[0] in "ab" for pair in pairs)
