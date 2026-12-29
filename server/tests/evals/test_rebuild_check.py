"""The rebuild check, run with a pretend model that always says the same."""

import asyncio

import pytest

from evals.rebuild import ChosenModel, Kept, check, report
from evals.schemas import ExpectedItem, ItemType, Note, NoteKind, SampleSet
from sonder.ai_gateway.service import Prompt, Reply, StandInProvider
from sonder.database.service import Database
from sonder.extraction.answers import NoteReading
from sonder.extraction.match_answers import Comparison, Verdict
from tests.conftest import empty_database, migrate

ANSWER = '{"items": [{"type": "person", "name": "Ana", "quote": "Ana"}], "links": []}'
# The stand-in thinks each is someone else, which leaves a merge for you to make.
ANA = ExpectedItem(who="ana", type=ItemType.PERSON, name="Ana")
SAMPLES = SampleSet(
    notes=tuple(
        Note(
            id=f"n{number}",
            kind=NoteKind.JOURNAL,
            text=f"Saw Ana, day {number}.",
            items=(ANA,),
        )
        for number in range(3)
    ),
    related=(),
)


class Model(StandInProvider):
    async def complete(self, prompt: Prompt) -> Reply:
        if prompt.shape is NoteReading:
            return await super().complete(prompt)
        # One verdict for each thing it is compared with.
        others = len(prompt.texts) - 1
        apart = Comparison(
            verdicts=(Verdict.DIFFERENT,) * others,
            reasons=("No shared fact.",) * others,
        )
        return await StandInProvider("stand-in", apart.model_dump_json()).complete(
            prompt
        )


def test_nothing_decided_does_not_pass() -> None:
    assert not Kept(rejected=0, came_back=0, merged=0, undone=0).passed
    assert "FAIL" in report(Kept(rejected=2, came_back=1, merged=0, undone=0))


@pytest.mark.integration
def test_a_rejection_and_a_merge_outlast_reading_again() -> None:
    with empty_database() as settings:
        migrate(settings)

        async def main() -> Kept:
            database = Database(settings.database_url)
            try:
                model = Model("stand-in", ANSWER)
                models = ChosenModel(database, settings, model)
                return await check(database, models, SAMPLES)
            finally:
                await database.close()

        kept = asyncio.run(main())

    assert kept == Kept(rejected=1, came_back=0, merged=1, undone=0)
    assert kept.passed
