"""The scoring of contradictions, with a pretend model."""

import asyncio

import pytest

from evals.contradictions import (
    ClashScore,
    ClashScoring,
    PairSet,
    clashes_report,
    load_pairs,
)
from evals.throwaway import empty_database, migrate
from sonder.database.service import Database
from sonder.extraction.service import note_tasks
from sonder.settings import Settings
from tests.extraction.test_linking import PretendModels


class AlwaysClashes(PretendModels):
    """Says every pair sent cannot both be true."""

    def _answer(self, task: str, passages: list[str]) -> object:
        return {
            "contradicts": True,
            "reason": "Both cannot be.",
            "first_quote": passages[0],
            "second_quote": passages[1],
        }


@pytest.mark.integration
def test_a_run_is_counted() -> None:
    every = load_pairs().pairs
    pairs = PairSet(pairs=(every[0], every[-1]))

    async def work(settings: Settings) -> ClashScore:
        database = Database(settings.database_url)
        try:
            tasks = note_tasks(database, settings, AlwaysClashes().transport)
            return await ClashScoring(database, tasks).run(pairs)
        finally:
            await database.close()

    with empty_database() as settings:
        migrate(settings)
        score = asyncio.run(work(settings))

    assert score == ClashScore(found=1, clashing=1, false_alarms=1, consistent=1)


def test_half_the_pairs_clash() -> None:
    pairs = load_pairs().pairs

    assert (len(pairs), sum(pair.clashes for pair in pairs)) == (10, 5)


def test_missing_two_or_crying_wolf_twice_fails() -> None:
    good = ClashScore(found=4, clashing=5, false_alarms=1, consistent=5)

    assert good.passed()
    assert not good.model_copy(update={"found": 3}).passed()
    assert not good.model_copy(update={"false_alarms": 2}).passed()
    assert clashes_report((good,)).startswith("Run 1: PASS")
