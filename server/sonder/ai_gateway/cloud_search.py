"""OpenAI's embedding models, for the text and search words a cloud may have.

See cloud-search.md. Each call is counted under the monthly limit.
"""

import httpx2
from pydantic import BaseModel, ConfigDict, SecretStr

from sonder.accounts.service import AccountId
from sonder.ai_gateway import spending
from sonder.ai_gateway.local_models import EMBEDDING_MODEL
from sonder.ai_gateway.prices import Price, Rate
from sonder.ai_gateway.providers import Vectors
from sonder.ai_gateway.schemas import (
    CallResult,
    CapReachedError,
    KeyRejectedError,
    ModelFailedError,
    ModelTimeoutError,
    ModelUnavailableError,
    Usage,
)
from sonder.ai_gateway.server_calls import bearer, send
from sonder.database.service import Database

ADDRESS = "https://api.openai.com"
# Millionths of a dollar for a million tokens. Only what is sent costs.
SEARCH_PRICES = {
    "text-embedding-3-small": Price(normal=Rate(input=20_000, output=0)),
    "text-embedding-3-large": Price(normal=Rate(input=130_000, output=0)),
}
SEARCH_MODELS = tuple(SEARCH_PRICES)
# How close two texts must be to count. bge-m3's was measured on the sample
# notes. OpenAI's models score lower, and their figure is a guess until tried.
_LOCAL_LEAST = 0.45
_CLOUD_LEAST = 0.3


def least_similarity(model: str) -> float:
    return _CLOUD_LEAST if model in SEARCH_PRICES else _LOCAL_LEAST


def is_search_model(model: str) -> bool:
    return model != EMBEDDING_MODEL and model in SEARCH_PRICES


class SearchModelChoice(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    # Empty means bge-m3, on your own computer or the hosted server.
    search_model: str = ""


class _Request(BaseModel):
    model: str
    input: tuple[str, ...]


class _Vector(BaseModel):
    index: int
    embedding: tuple[float, ...]


class _Tokens(BaseModel):
    prompt_tokens: int = 0


class _Answer(BaseModel):
    data: tuple[_Vector, ...]
    usage: _Tokens = _Tokens()


class CloudEmbedder:
    def __init__(
        self,
        model: str,
        key: SecretStr,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self._model = model
        self._key = key
        self._transport = transport

    @property
    def model(self) -> str:
        return self._model

    @property
    def price(self) -> Price:
        return SEARCH_PRICES[self._model]

    async def embed(self, texts: tuple[str, ...]) -> Vectors:
        request = _Request(model=self._model, input=texts)
        content = await send(
            ADDRESS, "v1/embeddings", request, bearer(self._key), self._transport
        )
        answer = _Answer.model_validate_json(content)
        ordered = sorted(answer.data, key=lambda vector: vector.index)
        return Vectors(
            vectors=tuple(vector.embedding for vector in ordered),
            usage=Usage(input_tokens=answer.usage.prompt_tokens),
        )


def usable(reply: Vectors, asked: int) -> bool:
    """One vector for each text, all of one size."""
    sizes = {len(vector) for vector in reply.vectors}
    return len(reply.vectors) == asked and len(sizes) == 1 and 0 not in sizes


async def counted_vectors(
    database: Database,
    owner: AccountId,
    task: str,
    embedder: CloudEmbedder,
    texts: tuple[str, ...],
) -> Vectors:
    """Reserves the cost, calls, then records what was really used."""
    # A token is at least one byte, so the bytes are never fewer than the tokens.
    most = embedder.price.cost(sum(len(text.encode()) for text in texts), 0)
    key = await spending.book(database, owner, task, embedder.model, most)
    if key is None:
        raise CapReachedError
    try:
        reply = await embedder.embed(texts)
    except ModelTimeoutError:
        await spending.settle(database, owner, key, CallResult.FAILED, None)
        raise
    except ModelUnavailableError:
        await spending.release(database, owner, key)
        raise
    except KeyRejectedError:
        await spending.settle(database, owner, key, CallResult.FAILED, Usage())
        raise
    except Exception:
        await spending.settle(database, owner, key, CallResult.FAILED, None)
        # The cause is dropped: it may quote the text that was sent.
        raise ModelFailedError from None
    good = usable(reply, len(texts))
    tokens = reply.usage.input_tokens
    used = Usage(input_tokens=tokens, cost_microdollars=embedder.price.cost(tokens, 0))
    result = CallResult.ANSWERED if good else CallResult.INVALID_ANSWER
    await spending.settle(database, owner, key, result, used if tokens else None)
    return reply
