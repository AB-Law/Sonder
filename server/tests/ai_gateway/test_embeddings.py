"""Embeddings through the gateway: they stay on your own computer."""

import asyncio
import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path

import httpx2
import pytest
from pydantic import HttpUrl, SecretStr
from sqlalchemy import text

from sonder.ai_gateway.ollama_messages import EmbedRequest
from sonder.ai_gateway.service import (
    AccountModels,
    AiGateway,
    AiRequest,
    CallResult,
    CloudSettings,
    Company,
    Embedder,
    Embeddings,
    InvalidAnswerError,
    KeyVault,
    ModelFailedError,
    ModelUnavailableError,
    NoAiError,
    Place,
    RunsOn,
    StandInEmbedder,
    StandInProvider,
    UnreadablePassageError,
    Usage,
    Vectors,
)
from sonder.database.service import Database
from sonder.notes.service import NotePrivacy, PrivacySetting
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER
from tests.ai_gateway.test_gateway import (
    Passage,
    journal_entry,
    two_accounts,
    written,
)

__all__ = ["two_accounts"]

pytestmark = pytest.mark.integration

Work = Callable[[Database], Awaitable[None]]
Run = Callable[[Work], None]


@pytest.fixture
def run(two_accounts: Settings) -> Run:
    def with_database(work: Work) -> None:
        async def main() -> None:
            database = Database(two_accounts.database_url)
            try:
                async with database.transaction() as session:
                    await session.execute(
                        text("TRUNCATE object, ai_call, ai_setting, ai_key CASCADE")
                    )
                await work(database)
            finally:
                await database.close()

        asyncio.run(main())

    return with_database


async def embed(gateway: AiGateway, *passages: Passage) -> tuple[Embeddings, ...]:
    request = AiRequest(task="embed_paragraphs", passages=passages)
    return await gateway.embed(OWNER, request)


def with_embedder(database: Database, embedder: Embedder | None) -> AiGateway:
    # A cloud model is there, and must never matter.
    return AiGateway(database, {Place.CLOUD: StandInProvider("cloud")}, embedder)


def test_each_paragraph_gets_its_own_numbers(run: Run) -> None:
    async def work(database: Database) -> None:
        _, story = await written(database, "A story")
        private = await journal_entry(database, "A secret day")
        gateway = with_embedder(database, StandInEmbedder())

        (found,) = await embed(gateway, story, private, story)

        assert found.model == "stand-in-embedder"
        assert found.vectors == {story: (7.0, 2.0), private: (12.0, 3.0)}
        (call,) = await gateway.calls(OWNER)
        assert (call.task, call.model) == ("embed_paragraphs", "stand-in-embedder")
        assert (call.place, call.result) == (Place.LOCAL, CallResult.ANSWERED)
        assert "secret" not in call.model_dump_json()
        assert await gateway.calls(OTHER) == ()

    run(work)


def test_a_no_ai_note_is_refused_and_nothing_is_sent(run: Run) -> None:
    async def work(database: Database) -> None:
        note, refused = await written(database, "Never for AI")
        _, story = await written(database, "A story")
        await NotePrivacy(database).choose(OWNER, note.note_id, PrivacySetting.NO_AI)
        embedder = StandInEmbedder()
        gateway = with_embedder(database, embedder)

        for passages in ([refused], [story, refused]):
            with pytest.raises(NoAiError):
                await embed(gateway, *passages)

        assert embedder.received == []
        assert await gateway.calls(OWNER) == ()

    run(work)


def test_another_accounts_paragraph_is_refused(run: Run) -> None:
    async def work(database: Database) -> None:
        _, mine = await written(database, "Mine")
        embedder = StandInEmbedder()
        request = AiRequest(task="embed_paragraphs", passages=(mine,))

        with pytest.raises(UnreadablePassageError):
            await with_embedder(database, embedder).embed(OTHER, request)

        assert embedder.received == []

    run(work)


def test_without_a_local_model_the_cloud_is_not_used(run: Run) -> None:
    async def work(database: Database) -> None:
        _, story = await written(database, "A story")

        with pytest.raises(ModelUnavailableError):
            await embed(with_embedder(database, None), story)

    run(work)


@dataclass
class OddEmbedder:
    """Answers with what it is given, or fails, quoting the text."""

    answer: tuple[tuple[float, ...], ...] | None
    model: str = "odd"

    async def embed(self, texts: tuple[str, ...]) -> Vectors:
        if self.answer is None:
            raise RuntimeError(f"cannot read {texts}")
        return Vectors(vectors=self.answer, usage=Usage())


@pytest.mark.parametrize(
    "answer",
    [(), ((1.0,),), ((1.0,), (1.0, 2.0)), ((), ()), ((1.0,), (2.0,), (3.0,))],
)
def test_numbers_that_do_not_fit_the_paragraphs_are_refused(
    run: Run, answer: tuple[tuple[float, ...], ...]
) -> None:
    async def work(database: Database) -> None:
        _, first = await written(database, "One")
        _, second = await written(database, "Two")
        gateway = with_embedder(database, OddEmbedder(answer))

        with pytest.raises(InvalidAnswerError):
            await embed(gateway, first, second)

        (call,) = await gateway.calls(OWNER)
        assert call.result is CallResult.INVALID_ANSWER

    run(work)


def test_a_failure_is_recorded_and_quotes_no_text(run: Run) -> None:
    async def work(database: Database) -> None:
        _, passage = await written(database, "Secret words")
        gateway = with_embedder(database, OddEmbedder(None))

        with pytest.raises(ModelFailedError) as failed:
            await embed(gateway, passage)

        assert "Secret" not in str(failed.value)
        assert failed.value.__suppress_context__
        (call,) = await gateway.calls(OWNER)
        assert call.result is CallResult.FAILED

    run(work)


@dataclass
class Network:
    """Every request that would leave the program, from any model."""

    requests: list[httpx2.Request] = field(default_factory=list[httpx2.Request])

    def answer(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        if request.url.path == "/api/embed":
            sent = EmbedRequest.model_validate_json(request.content)
            return httpx2.Response(200, json={"embeddings": [[1.0]] * len(sent.input)})
        return httpx2.Response(200, json={})


def test_with_a_cloud_key_saved_the_text_still_stays_here(
    run: Run, two_accounts: Settings, tmp_path: Path
) -> None:
    settings = two_accounts.model_copy(
        update={
            "secret_file": tmp_path / "secret.key",
            "ollama_url": HttpUrl("http://localhost:11434"),
        }
    )

    async def work(database: Database) -> None:
        network = Network()
        transport = httpx2.MockTransport(network.answer)
        cloud = CloudSettings(database, KeyVault(settings.secret_file), transport)
        await cloud.save_key(OWNER, Company.ANTHROPIC, SecretStr("sk-ant-made-up"))
        await cloud.set_runs_on(OWNER, RunsOn.CLOUD)
        note, passage = await written(database, "Asha may go anywhere")
        await NotePrivacy(database).choose(
            OWNER, note.note_id, PrivacySetting.CLOUD_ALLOWED
        )
        assert await cloud.cloud_model(OWNER) is not None

        gateway = await AccountModels(database, settings, transport).gateway(OWNER)
        await embed(gateway, passage)

        assert {request.url.host for request in network.requests} == {"localhost"}
        sent = json.loads(network.requests[-1].content)
        assert sent["input"] == ["Asha may go anywhere"]

    run(work)
