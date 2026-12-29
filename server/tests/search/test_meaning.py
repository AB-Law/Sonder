"""Search by meaning, on a real database with a pretend Ollama."""

import json
from collections.abc import Callable
from uuid import UUID, uuid4

import httpx2
import pytest
from sqlalchemy import text

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AccountModels, AiGateway, Place
from sonder.extraction.service import EmbedNote
from sonder.notes.service import NotePrivacy, Notes, PrivacySetting
from sonder.search.meaning_service import (
    MatchedBy,
    MeaningSearch,
    MeaningState,
    SearchResult,
)
from sonder.search.service import SearchQuery
from tests.accounts_in_database import OTHER, OWNER
from tests.extraction.builders import Setup
from tests.extraction.conftest import Work, run, two_accounts
from tests.notes.builders import change, new_note

pytestmark = pytest.mark.integration
__all__ = ["run", "two_accounts"]

Run = Callable[[Work], None]

# What the pretend model "understands": words of one topic mean the same.
TOPICS = (("ambition", "power"), ("rain", "monsoon"))


def _numbers(words: str) -> list[float]:
    found = [float(any(w in words.lower() for w in topic)) for topic in TOPICS]
    # The last one keeps text with no topic away from every topic.
    return [*found, 0.0 if any(found) else 1.0]


class Library:
    """Notes of one account, embedded as the worker would, and searched."""

    def __init__(self, setup: Setup) -> None:
        self.setup = setup
        self.off = False
        self.transport = httpx2.MockTransport(self._reply)
        models = AccountModels(setup.database, setup.settings, self.transport)
        self.task = EmbedNote(setup.database, models)
        self.meaning = MeaningSearch(setup.database, models)

    async def _reply(self, request: httpx2.Request) -> httpx2.Response:
        if self.off:
            raise httpx2.ConnectError("off", request=request)
        if request.url.path == "/api/show":
            return httpx2.Response(200, json={})
        texts = [str(words) for words in json.loads(request.content)["input"]]
        return httpx2.Response(200, json={"embeddings": [_numbers(t) for t in texts]})

    async def write(self, *lines: str, owner: AccountId = OWNER) -> UUID:
        note = new_note(*((uuid4(), line) for line in lines))
        notes = Notes(self.setup.database)
        await notes.create(owner, note)
        store = await self.task.read(owner, await notes.latest(owner, note.note_id))
        async with self.setup.database.transaction() as session:
            await store(session)
        return note.note_id

    async def search(
        self, words: str, owner: AccountId = OWNER, **filters: object
    ) -> SearchResult:
        query = SearchQuery.model_validate({"words": words, **filters})
        return await self.meaning.search(owner, query)

    async def found(self, words: str, **filters: object) -> list[UUID]:
        result = await self.search(words, OWNER, **filters)
        return [match.note_id for match in result.matches]


def test_a_note_is_found_by_what_it_means(run: Run) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        note = await library.write("A diary", "Ambition wears a good coat")
        await library.write("Buy bin bags")

        result = await library.search("wanting power")

        assert result.meaning is MeaningState.USED
        [match] = result.matches
        assert (match.note_id, match.matched_by) == (note, MatchedBy.MEANING)
        assert (match.name, match.snippet) == ("A diary", "Ambition wears a good coat")

    run(work)


def test_notes_with_the_words_come_first_and_once(run: Run) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        meant = await library.write("Monsoon again")
        exact = await library.write("rain", "more rain")

        result = await library.search("rain")

        assert [(m.note_id, m.matched_by) for m in result.matches] == [
            (exact, MatchedBy.WORDS),
            (meant, MatchedBy.MEANING),
        ]
        assert await library.found("rain", limit=1) == [exact]

    run(work)


def test_another_account_finds_nothing(run: Run) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        await library.write("Ambition")

        result = await library.search("wanting power", owner=OTHER)

        assert result.matches == ()

    run(work)


def test_with_the_model_off_word_matches_still_come(run: Run) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        exact = await library.write("power cut")
        await library.write("Ambition")
        library.off = True

        result = await library.search("power")

        assert result.meaning is MeaningState.UNAVAILABLE
        assert [match.note_id for match in result.matches] == [exact]

    run(work)


@pytest.mark.parametrize("words", ['"wanting power"', "power -coat", "🌱"])
def test_asking_for_exact_words_leaves_meaning_out(run: Run, words: str) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        await library.write("Ambition")

        result = await library.search(words)

        assert (result.meaning, result.matches) == (MeaningState.NOT_USED, ())

    run(work)


def test_a_note_marked_no_ai_since_is_not_found_by_meaning(run: Run) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        note = await library.write("Ambition")
        await NotePrivacy(setup.database).choose(OWNER, note, PrivacySetting.NO_AI)

        assert await library.found("wanting power") == []

    run(work)


def test_removed_words_are_not_found_by_meaning(run: Run) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        note_id = await library.write("Ambition")
        notes = Notes(setup.database)
        latest = await notes.latest(OWNER, note_id)
        # Saved, and not embedded again yet.
        await notes.save(OWNER, change(latest.version, (uuid4(), "Bin bags")))

        assert await library.found("wanting power") == []

    run(work)


def test_the_filters_hold_for_meaning_too(run: Run) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        note = await library.write("Ambition")

        since = "2000-01-01T00:00:00Z"
        assert await library.found("wanting power", edited_from=since) == [note]
        assert await library.found("wanting power", edited_before=since) == []
        assert await library.found("wanting power", type_id=str(uuid4())) == []

    run(work)


def test_the_search_is_recorded_as_local_with_no_text(run: Run) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        await library.search("wanting power")

        [call] = await AiGateway(setup.database, {}).calls(OWNER)
        assert (call.task, call.place) == ("search_notes", Place.LOCAL)
        async with setup.database.transaction() as session:
            row = await session.scalar(text("SELECT ai_call::text FROM ai_call"))
        assert "wanting" not in str(row)

    run(work)
