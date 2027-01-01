"""The cloud search model: only text a cloud may read goes to it."""

import asyncio
import json
from collections.abc import Awaitable, Callable, Iterator
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from uuid import uuid4

import httpx2
import pytest
from pydantic import SecretStr

from sonder.ai_gateway.service import (
    AccountModels,
    AiRequest,
    CapReachedError,
    CloudSettings,
    Company,
    KeyVault,
    ModelUnavailableError,
    Place,
    RunsOn,
)
from sonder.database.service import Database
from sonder.notes.service import DailyPages, Notes
from sonder.search.meanings import Meanings
from sonder.settings import Settings
from tests.accounts_in_database import OWNER, add_account
from tests.conftest import empty_database, migrate
from tests.notes.builders import change, new_note

pytestmark = pytest.mark.integration

MODEL = "text-embedding-3-small"
IDEA = "A lighthouse that only shines for ships that are lost"
DIARY = "Today I told nobody how frightened I was"


@dataclass
class Network:
    """OpenAI's embeddings. Your own computer has nothing running."""

    sent: list[str] = field(default_factory=list[str])

    def answer(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.host != "api.openai.com":
            return httpx2.Response(503)
        texts: list[str] = json.loads(request.content)["input"]
        self.sent += texts
        data = [{"index": i, "embedding": [1.0, 2.0]} for i in range(len(texts))]
        reply = {"data": data, "usage": {"prompt_tokens": 1000}}
        return httpx2.Response(200, json=reply)


@dataclass
class Setup:
    database: Database
    settings: Settings
    network: Network = field(default_factory=Network)

    @property
    def transport(self) -> httpx2.MockTransport:
        return httpx2.MockTransport(self.network.answer)

    def cloud(self) -> CloudSettings:
        vault = KeyVault(self.settings.secret_file)
        return CloudSettings(self.database, vault, self.transport)

    def models(self) -> AccountModels:
        return AccountModels(self.database, self.settings, self.transport)

    async def choose(self) -> None:
        key = SecretStr("sk-made-up")
        await self.cloud().save_key(OWNER, Company.OPENAI, key)
        await self.cloud().set_runs_on(OWNER, RunsOn.CLOUD)
        await self.cloud().set_search_model(OWNER, MODEL)


@pytest.fixture
def settings(tmp_path: Path) -> Iterator[Settings]:
    with empty_database() as empty:
        migrate(empty)
        add_account(empty)
        yield empty.model_copy(update={"secret_file": tmp_path / "ai.key"})


def run(settings: Settings, work: Callable[[Setup], Awaitable[None]]) -> None:
    async def opened() -> None:
        database = Database(settings.database_url)
        try:
            await work(Setup(database, settings))
        finally:
            await database.close()

    asyncio.run(opened())


async def idea(setup: Setup) -> AiRequest:
    key = uuid4()
    note = new_note((key, IDEA))
    await Notes(setup.database).create(OWNER, note)
    return AiRequest(task="embed_note", passages=((note.note_id, key),))


def test_an_idea_goes_to_openai_and_its_cost_is_counted(settings: Settings) -> None:
    async def work(setup: Setup) -> None:
        await setup.choose()
        gateway = await setup.models().gateway(OWNER)

        (made,) = await gateway.embed(OWNER, await idea(setup))

        assert made.model == MODEL
        assert setup.network.sent == [IDEA]
        spending = await setup.cloud().spending(OWNER)
        assert spending.spent_microdollars == 20

    run(settings, work)


def test_a_journal_page_waits_for_your_own_computer(settings: Settings) -> None:
    async def work(setup: Setup) -> None:
        await setup.choose()
        page = await DailyPages(setup.database).page(OWNER, date(2026, 1, 1))
        key = uuid4()
        version = page.note.version
        await Notes(setup.database).save(OWNER, change(version, (key, DIARY)))
        request = AiRequest(task="embed_note", passages=((version.note_id, key),))
        gateway = await setup.models().gateway(OWNER)

        with pytest.raises(ModelUnavailableError):
            await gateway.embed(OWNER, request)

        assert setup.network.sent == []

    run(settings, work)


def test_search_words_go_out_only_in_the_cloud(settings: Settings) -> None:
    async def work(setup: Setup) -> None:
        await setup.choose()
        home = await setup.models().choosing(Place.LOCAL).gateway(OWNER)
        with pytest.raises(ModelUnavailableError):
            await home.embed_query(OWNER, "kept here")
        away = await setup.models().gateway(OWNER)
        (found,) = await away.embed_query(OWNER, "lost ships")
        await setup.cloud().set_runs_on(OWNER, RunsOn.COMPUTER)
        back = await setup.models().gateway(OWNER)
        with pytest.raises(ModelUnavailableError):
            await back.embed_query(OWNER, "kept here too")

        assert found.model == MODEL
        assert setup.network.sent == ["lost ships"]

    run(settings, work)


def test_the_monthly_limit_stops_it(settings: Settings) -> None:
    async def work(setup: Setup) -> None:
        await setup.choose()
        await setup.cloud().set_cap(OWNER, 0)
        gateway = await setup.models().gateway(OWNER)

        request = await idea(setup)

        with pytest.raises(CapReachedError):
            await gateway.embed(OWNER, request)

        assert setup.network.sent == []

    run(settings, work)


def test_notes_are_read_again_when_the_model_changes(settings: Settings) -> None:
    async def work(setup: Setup) -> None:
        await setup.choose()
        request = await idea(setup)
        note_id = request.passages[0][0]
        meanings = Meanings(setup.database)
        made = await (await setup.models().gateway(OWNER)).embed(OWNER, request)
        async with setup.database.transaction() as session:
            await meanings.replace_in(session, OWNER, note_id, made)

        assert await meanings.made_by_another_model(OWNER, "bge-m3", MODEL) == set()
        assert await meanings.made_by_another_model(OWNER, "bge-m3") == {note_id}

    run(settings, work)
