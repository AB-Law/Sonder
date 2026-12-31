"""HOST-12: on a hosted server a new note is found by meaning.

The model beside the server is a pretend Ollama. No model there reads notes.
"""

import asyncio
import json
from collections.abc import Iterator
from datetime import timedelta
from uuid import UUID

import httpx2
import pytest
from fastapi.testclient import TestClient
from pydantic import HttpUrl

from sonder.accounts.service import AccountId, Accounts
from sonder.ai_gateway.service import EMBEDDING_MODEL, AccountModels
from sonder.api.app import create_app
from sonder.database.service import Database
from sonder.extraction.schemas import Timing
from sonder.search.meaning_service import MeaningSearch, MeaningState, SearchResult
from sonder.search.service import SearchQuery
from sonder.settings import Settings
from sonder.worker.app import run_worker
from tests.api.test_hosted import invitation, join, write_note
from tests.conftest import empty_database, migrate

pytestmark = pytest.mark.integration


class ServersOllama:
    """Says yes to any model, so only Sonder keeps a language model unused."""

    def __init__(self) -> None:
        self.asked: list[tuple[str, str]] = []
        self.transport = httpx2.MockTransport(self._reply)

    def _reply(self, request: httpx2.Request) -> httpx2.Response:
        self.asked.append((request.url.host, request.url.path))
        sent = json.loads(request.content)
        if request.url.path == "/api/show":
            return httpx2.Response(200, json={})
        assert sent["model"] == f"{EMBEDDING_MODEL}:local"
        numbers = [_numbers(str(words)) for words in sent["input"]]
        return httpx2.Response(200, json={"embeddings": numbers})


def _numbers(words: str) -> list[float]:
    """ "ambition" and "power" mean the same to it."""
    close = any(word in words.lower() for word in ("ambition", "power"))
    return [1.0, 0.0] if close else [0.0, 1.0]


@pytest.fixture
def hosted() -> Iterator[Settings]:
    with empty_database() as settings:
        migrate(settings)
        yield settings.model_copy(
            update={"hosted": True, "ollama_url": HttpUrl("http://meaning:11434")}
        )


async def _search(
    settings: Settings, ollama: ServersOllama, words: str
) -> tuple[AccountId, SearchResult]:
    database = Database(settings.database_url)
    try:
        [owner] = await Accounts(database).owner_ids()
        models = AccountModels(database, settings, ollama.transport)
        search = MeaningSearch(database, models)
        query = SearchQuery.model_validate({"words": words})
        return owner, await search.search(owner, query)
    finally:
        await database.close()


def test_host_12_a_new_note_is_found_by_meaning(
    hosted: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    ollama = ServersOllama()
    with TestClient(create_app(hosted)) as client:
        join(client, "asha", invitation(hosted, capsys))
        note_id, _ = write_note(client, "Ambition wears a good coat")

        # No pause after the save, so that every job the note needs is tried.
        work = run_worker(
            hosted,
            wait=False,
            timing=Timing(pause=timedelta(0)),
            transport=ollama.transport,
        )
        asyncio.run(work)
        _, result = asyncio.run(_search(hosted, ollama, "wanting power"))

        status = client.get("/ai/local").json()
        waiting = {job["task"] for job in client.get("/ai/jobs").json()}

    assert result.meaning is MeaningState.USED
    assert [match.note_id for match in result.matches] == [UUID(note_id)]
    # The server's Ollama turns text into numbers. It is never asked to read it.
    assert {host for host, _ in ollama.asked} == {"meaning"}
    assert "/api/chat" not in {path for _, path in ollama.asked}
    assert (status["state"], status["address"]) == ("off", "")
    # Reading it waits for a cloud key: there is no model here to do it.
    assert "read_and_link" in waiting
    assert "embed_note" not in waiting
