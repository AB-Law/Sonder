"""The gateway on a real database, with two accounts and stand-in models."""

import asyncio
from collections.abc import Awaitable, Callable, Iterator
from dataclasses import dataclass
from datetime import date
from uuid import UUID, uuid4

import pytest
from pydantic import BaseModel, HttpUrl
from sqlalchemy import create_engine, text

from sonder.ai_gateway.service import (
    AiGateway,
    AiRequest,
    CallResult,
    InvalidAnswerError,
    ModelFailedError,
    ModelUnavailableError,
    NoAiError,
    OllamaProvider,
    Place,
    Prompt,
    Provider,
    Reply,
    StandInProvider,
    UnreadablePassageError,
)
from sonder.database.service import Database, sqlalchemy_url
from sonder.notes.service import (
    DailyPages,
    NewNote,
    NotePrivacy,
    Notes,
    PrivacySetting,
)
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER, add_account
from tests.conftest import empty_database, migrate
from tests.notes.builders import change, new_note

pytestmark = pytest.mark.integration

ANSWER = '{"names": ["Asha"]}'
# A note ID and the ID of one of its paragraphs.
Passage = tuple[UUID, UUID]


class Names(BaseModel):
    names: list[str]


@dataclass
class Setup:
    database: Database
    local: StandInProvider
    cloud: StandInProvider

    def gateway(self, providers: dict[Place, Provider] | None = None) -> AiGateway:
        both: dict[Place, Provider] = {Place.LOCAL: self.local, Place.CLOUD: self.cloud}
        return AiGateway(self.database, both if providers is None else providers)

    async def ask(self, *passages: Passage, gateway: AiGateway | None = None) -> Names:
        request = AiRequest(task="find_people", passages=passages)
        return await (gateway or self.gateway()).ask(OWNER, request, Names)


Work = Callable[[Setup], Awaitable[None]]


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    """A copy allows one account, so this database has that limit taken off."""
    with empty_database() as settings:
        migrate(settings)
        engine = create_engine(sqlalchemy_url(settings.database_url))
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE account DROP CONSTRAINT ck_account_only_one")
            )
        engine.dispose()
        add_account(settings, OWNER)
        add_account(settings, OTHER)
        yield settings


@pytest.fixture
def run(two_accounts: Settings) -> Callable[[Work], None]:
    def with_gateway(work: Work) -> None:
        async def main() -> None:
            database = Database(two_accounts.database_url)
            try:
                async with database.transaction() as session:
                    await session.execute(
                        text("TRUNCATE object, ai_call, ai_setting CASCADE")
                    )
                local = StandInProvider("stand-in-local", ANSWER)
                cloud = StandInProvider("stand-in-cloud", ANSWER)
                await work(Setup(database, local, cloud))
            finally:
                await database.close()

        asyncio.run(main())

    return with_gateway


Run = Callable[[Work], None]


async def written(database: Database, words: str) -> tuple[NewNote, Passage]:
    key = uuid4()
    note = new_note((key, words))
    await Notes(database).create(OWNER, note)
    return note, (note.note_id, key)


async def journal_entry(database: Database, words: str) -> Passage:
    page = await DailyPages(database).page(OWNER, date(2026, 1, 1))
    version, key = page.note.version, uuid4()
    await Notes(database).save(OWNER, change(version, (key, words)))
    return version.note_id, key


def test_priv_1_a_journal_entry_never_reaches_the_cloud(run: Run) -> None:
    async def work(setup: Setup) -> None:
        passage = await journal_entry(setup.database, "A hard day with Asha")

        assert (await setup.ask(passage)).names == ["Asha"]
        without_local = setup.gateway({Place.CLOUD: setup.cloud})
        with pytest.raises(ModelUnavailableError):
            await setup.ask(passage, gateway=without_local)

        assert setup.cloud.received == []
        assert [p.texts for p in setup.local.received] == [("A hard day with Asha",)]

    run(work)


def test_priv_4_with_the_local_model_off_a_journal_entry_waits(run: Run) -> None:
    async def work(setup: Setup) -> None:
        passage = await journal_entry(setup.database, "A hard day")
        # Nothing listens on port 1, as when Ollama is closed.
        off = OllamaProvider(HttpUrl("http://127.0.0.1:1"), "gemma4:12b")
        gateway = setup.gateway({Place.LOCAL: off, Place.CLOUD: setup.cloud})

        with pytest.raises(ModelUnavailableError):
            await setup.ask(passage, gateway=gateway)

        assert setup.cloud.received == []
        assert await gateway.calls(OWNER) == ()

    run(work)


def test_priv_8_a_no_ai_note_reaches_no_model(run: Run) -> None:
    async def work(setup: Setup) -> None:
        note, passage = await written(setup.database, "Never for AI")
        _, public = await written(setup.database, "A story")
        await NotePrivacy(setup.database).choose(
            OWNER, note.note_id, PrivacySetting.NO_AI
        )

        for passages in ([passage], [public, passage]):
            with pytest.raises(NoAiError):
                await setup.ask(*passages)

        assert setup.local.received == setup.cloud.received == []
        assert await setup.gateway().calls(OWNER) == ()

    run(work)


def test_private_and_public_text_together_stay_local(run: Run) -> None:
    async def work(setup: Setup) -> None:
        _, public = await written(setup.database, "A story")
        private = await journal_entry(setup.database, "A secret")

        await setup.ask(public, private)
        await setup.ask(public)

        assert [p.texts for p in setup.local.received] == [("A story", "A secret")]
        assert [p.texts for p in setup.cloud.received] == [("A story",)]

    run(work)


def test_an_opted_in_journal_page_may_use_the_cloud(run: Run) -> None:
    async def work(setup: Setup) -> None:
        passage = await journal_entry(setup.database, "Fine to share")
        privacy = NotePrivacy(setup.database)
        await privacy.choose(OWNER, passage[0], PrivacySetting.CLOUD_ALLOWED)

        await setup.ask(passage)
        await privacy.choose(OWNER, passage[0], PrivacySetting.DEFAULT)
        await setup.ask(passage)

        assert len(setup.cloud.received) == len(setup.local.received) == 1

    run(work)


def test_another_accounts_or_a_missing_paragraph_is_refused(run: Run) -> None:
    async def work(setup: Setup) -> None:
        note, mine = await written(setup.database, "Mine")
        gateway = setup.gateway()
        request = AiRequest(task="find_people", passages=(mine,))

        with pytest.raises(UnreadablePassageError):
            await gateway.ask(OTHER, request, Names)
        with pytest.raises(UnreadablePassageError):
            await setup.ask(mine, (note.note_id, uuid4()))

        assert setup.local.received == setup.cloud.received == []

    run(work)


def test_each_call_is_recorded_without_text_for_its_owner(run: Run) -> None:
    async def work(setup: Setup) -> None:
        _, passage = await written(setup.database, "Three short words")

        await setup.ask(passage)

        (call,) = await setup.gateway().calls(OWNER)
        assert (call.task, call.model) == ("find_people", "stand-in-cloud")
        assert (call.place, call.result) == (Place.CLOUD, CallResult.ANSWERED)
        assert call.usage.input_tokens == 3
        assert "words" not in call.model_dump_json()
        assert await setup.gateway().calls(OTHER) == ()

    run(work)


class Broken:
    """Fails, quoting what it was sent, as a real library might."""

    model = "broken"
    price = StandInProvider("").price

    async def complete(self, prompt: Prompt) -> Reply:
        raise RuntimeError(f"cannot send {prompt.texts}")


def test_a_failure_is_recorded_and_quotes_no_text(run: Run) -> None:
    async def work(setup: Setup) -> None:
        _, passage = await written(setup.database, "Secret words")
        broken = setup.gateway({Place.CLOUD: Broken(), Place.LOCAL: setup.local})
        wrong = setup.gateway({Place.CLOUD: StandInProvider("wrong", "Secret words")})

        with pytest.raises(ModelFailedError) as failed:
            await setup.ask(passage, gateway=broken)
        with pytest.raises(InvalidAnswerError) as invalid:
            await setup.ask(passage, gateway=wrong)

        for raised in (failed, invalid):
            assert "Secret" not in str(raised.value)
            assert raised.value.__suppress_context__
        results = [call.result for call in await setup.gateway().calls(OWNER)]
        assert results == [CallResult.FAILED, CallResult.INVALID_ANSWER]
        # A cloud model that fails is not replaced by another one.
        assert setup.local.received == []

    run(work)
