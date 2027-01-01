"""Which embedding model each text goes to, and the record of each call."""

from collections.abc import Mapping, Sequence
from contextlib import suppress
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.ai_gateway import repository
from sonder.ai_gateway.cloud_search import CloudEmbedder, counted_vectors, usable
from sonder.ai_gateway.providers import Embedder, Vectors
from sonder.ai_gateway.schemas import (
    AiRequest,
    CallResult,
    Embeddings,
    GatewayError,
    InvalidAnswerError,
    ModelFailedError,
    ModelUnavailableError,
    NoAiError,
    Place,
    QueryEmbedding,
    Usage,
)
from sonder.ai_gateway.tables import AiCallRow
from sonder.database.service import Database
from sonder.notes.service import PrivacyLevel, ReadableParagraph

Key = tuple[UUID, UUID]


class EmbeddingCalls:
    def __init__(
        self,
        database: Database,
        embedder: Embedder | None,
        cloud: CloudEmbedder | None,
    ) -> None:
        self._database = database
        self._home = embedder
        # Only ever given paragraphs a cloud may read, and typed search words.
        self._cloud = cloud

    async def of(
        self,
        owner: AccountId,
        request: AiRequest,
        paragraphs: Sequence[ReadableParagraph],
    ) -> tuple[Embeddings, ...]:
        """Text a cloud may read goes to the cloud search model, if one is chosen.

        All else stays on your own computer, and goes first, so that nothing is
        paid for while it has to wait.
        """
        if any(p.level is PrivacyLevel.NO_AI for p in paragraphs):
            raise NoAiError
        home: dict[Key, str] = {}
        away: dict[Key, str] = {}
        keys = dict.fromkeys(request.passages)
        for key, paragraph in zip(keys, paragraphs, strict=True):
            allowed = paragraph.level is PrivacyLevel.CLOUD_ALLOWED
            (away if self._cloud and allowed else home)[key] = paragraph.text
        made: list[Embeddings] = []
        if home:
            if self._home is None:
                raise ModelUnavailableError
            reply = await self._local(
                owner, request.task, self._home, tuple(home.values())
            )
            made.append(_made(self._home.model, home, reply))
        if away and self._cloud:
            reply = await self._paid(
                owner, request.task, self._cloud, tuple(away.values())
            )
            made.append(_made(self._cloud.model, away, reply))
        return tuple(made)

    async def of_words(
        self, owner: AccountId, words: str
    ) -> tuple[QueryEmbedding, ...]:
        """The words go to a company only if its search model was chosen."""
        found: list[QueryEmbedding] = []
        if self._home is not None:
            with suppress(GatewayError):
                reply = await self._local(owner, "search_notes", self._home, (words,))
                found.append(_query(self._home.model, reply))
        if self._cloud is not None:
            with suppress(GatewayError):
                reply = await self._paid(owner, "search_notes", self._cloud, (words,))
                found.append(_query(self._cloud.model, reply))
        if not found:
            raise ModelUnavailableError
        return tuple(found)

    async def _paid(
        self,
        owner: AccountId,
        task: str,
        embedder: CloudEmbedder,
        texts: tuple[str, ...],
    ) -> Vectors:
        reply = await counted_vectors(self._database, owner, task, embedder, texts)
        if not usable(reply, len(texts)):
            raise InvalidAnswerError
        return reply

    async def _local(
        self,
        owner: AccountId,
        task: str,
        embedder: Embedder,
        texts: tuple[str, ...],
    ) -> Vectors:
        """Calls the model and records it. One vector per text, all one size."""
        row = AiCallRow(
            task=task,
            model=embedder.model,
            place=Place.LOCAL.value,
            result=CallResult.FAILED.value,
            **Usage().model_dump(),
        )
        try:
            reply = await embedder.embed(texts)
        except ModelUnavailableError:
            raise
        except Exception:
            await self._add(owner, row)
            raise ModelFailedError from None
        good = usable(reply, len(texts))
        result = CallResult.ANSWERED if good else CallResult.INVALID_ANSWER
        row.result = result.value
        row.input_tokens = reply.usage.input_tokens
        await self._add(owner, row)
        if not good:
            raise InvalidAnswerError
        return reply

    async def _add(self, owner: AccountId, row: AiCallRow) -> None:
        async with self._database.transaction() as session:
            repository.add(session, owner, row)


def _made(model: str, sent: Mapping[Key, str], reply: Vectors) -> Embeddings:
    return Embeddings(model=model, vectors=dict(zip(sent, reply.vectors, strict=True)))


def _query(model: str, reply: Vectors) -> QueryEmbedding:
    return QueryEmbedding(model=model, vector=reply.vectors[0])
