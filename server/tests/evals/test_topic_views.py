"""The scoring of views by date, with a pretend model."""

import asyncio

import pytest

from evals.throwaway import empty_database, migrate
from evals.topic_views import (
    PairSet,
    ViewScore,
    ViewScoring,
    load_pairs,
    views_report,
)
from sonder.database.service import Database
from sonder.extraction.service import note_tasks
from sonder.settings import Settings
from tests.extraction.test_linking import PretendModels


class Leeds(PretendModels):
    """Finds Leeds, and takes every paragraph sent as a view of it."""

    def _answer(self, task: str, passages: list[str]) -> object:
        if task == "find_views":
            return {"views": [{"topic": "Leeds", "quote": w} for w in passages]}
        return super()._answer(task, passages)


@pytest.mark.integration
def test_a_run_is_counted() -> None:
    pairs = PairSet(pairs=load_pairs().pairs[:1])

    async def work(settings: Settings) -> ViewScore:
        database = Database(settings.database_url)
        try:
            tasks = note_tasks(database, settings, Leeds("Leeds").transport)
            return await ViewScoring(database, tasks).run(pairs)
        finally:
            await database.close()

    with empty_database() as settings:
        migrate(settings)
        score = asyncio.run(work(settings))

    assert score == ViewScore(found=1, pairs=1, quotes=2, false_quotes=0)


def test_the_pairs_match_the_issue() -> None:
    pairs = load_pairs().pairs
    days = [said.day for pair in pairs for said in (pair.first, pair.second)]

    assert len(pairs) == 10
    # A day has one journal page, so no two views can share one.
    assert len(set(days)) == len(days)
    for pair in pairs:
        assert (pair.second.day - pair.first.day).days >= 365
        assert pair.topic in pair.first.text
        assert pair.topic in pair.second.text


def test_a_run_below_eight_in_ten_fails() -> None:
    seven = ViewScore(found=7, pairs=10, quotes=14, false_quotes=0)

    assert not seven.passed()
    assert seven.model_copy(update={"found": 8}).passed()
    assert views_report((seven,)).startswith("Run 1: FAIL")
