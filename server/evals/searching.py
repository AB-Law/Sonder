"""Scores search by meaning (SRCH-2): does a search find the note meant?

The sample notes are saved and embedded as your own would be, then searched.
"""

from uuid import UUID

from pydantic import TypeAdapter

from evals.dataset import NOTES
from evals.reading import save_sample, scoring_account
from evals.schemas import SampleSet, SearchCase
from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import (
    AccountModels,
    AiGateway,
    Embedder,
    ModelUnavailableError,
)
from sonder.database.service import Database
from sonder.extraction.service import EmbedNote
from sonder.notes.service import Notes
from sonder.search.meaning_service import MeaningSearch, MeaningState
from sonder.search.service import SearchQuery
from sonder.settings import Settings

# A note this far down the results still counts as found.
TOP = 5
LEAST_FOUND = 0.8


def cases() -> tuple[SearchCase, ...]:
    text = (NOTES / "searches.json").read_text(encoding="utf-8")
    return TypeAdapter(tuple[SearchCase, ...]).validate_json(text)


async def places(
    database: Database, models: AccountModels, samples: SampleSet
) -> tuple[int | None, ...]:
    """Where each case's note came in the results. None if it was not there.

    Needs an empty database. Raises a GatewayError if the model cannot be used.
    """
    owner = await scoring_account(database)
    notes, task = Notes(database), EmbedNote(database, models)
    ids: dict[str, UUID] = {}
    for sample in samples.notes:
        ids[sample.id] = await save_sample(notes, owner, sample)
        store = await task.read(owner, await notes.latest(owner, ids[sample.id]))
        async with database.transaction() as session:
            await store(session)
    search = MeaningSearch(database, models)
    found: list[int | None] = []
    for case in cases():
        result = await search.search(owner, SearchQuery(words=case.words))
        if result.meaning is MeaningState.UNAVAILABLE:
            raise ModelUnavailableError
        order = [match.note_id for match in result.matches]
        wanted = ids[case.finds]
        found.append(order.index(wanted) + 1 if wanted in order else None)
    return tuple(found)


class _Chosen(AccountModels):
    """Search with an embedder of your choosing."""

    def __init__(
        self, database: Database, settings: Settings, embedder: Embedder
    ) -> None:
        super().__init__(database, settings)
        self._chosen = database, embedder

    async def gateway(self, owner: AccountId) -> AiGateway:
        database, embedder = self._chosen
        return AiGateway(database, {}, embedder)


async def read_places(
    settings: Settings, samples: SampleSet, embedder: Embedder | None = None
) -> tuple[int | None, ...]:
    database = Database(settings.database_url)
    try:
        if embedder is None:
            models = AccountModels(database, settings)
        else:
            models = _Chosen(database, settings, embedder)
        return await places(database, models, samples)
    finally:
        await database.close()


def found_share(found: tuple[int | None, ...]) -> float:
    return sum(place is not None and place <= TOP for place in found) / len(found)


def search_report(found: tuple[int | None, ...]) -> str:
    rows = [
        f"{case.words:<40}{case.finds:<12}{'not found' if place is None else place}"
        for case, place in zip(cases(), found, strict=True)
    ]
    verdict = "PASS" if found_share(found) >= LEAST_FOUND else "FAIL"
    return "\n".join(
        [
            f"{'Searched for':<40}{'Wanted':<12}Place",
            *rows,
            "",
            f"{verdict}  At least 80% in the first {TOP}: {found_share(found):.0%}",
        ]
    )
