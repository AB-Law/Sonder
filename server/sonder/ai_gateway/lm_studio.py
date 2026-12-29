"""Models run by LM Studio on your own computer. Only the scoring uses them.

The app itself offers only approved Ollama models; see local-model.md.
"""

import httpx2
from pydantic import BaseModel, HttpUrl, JsonValue

from sonder.ai_gateway.local_models import check_local_address
from sonder.ai_gateway.ollama import TIMEOUT, TRY_LATER, ollama_client, post
from sonder.ai_gateway.ollama_messages import Message
from sonder.ai_gateway.providers import (
    Prompt,
    Reply,
    Vectors,
    instructions,
    json_shape,
)
from sonder.ai_gateway.schemas import ModelUnavailableError, Usage

# Without a limit, a model that starts repeating itself can go on for minutes.
MAX_ANSWER_TOKENS = 4_000


class _Format(BaseModel):
    type: str = "json_schema"
    json_schema: dict[str, JsonValue]


class _Request(BaseModel):
    """The parts of the OpenAI-style web API that are sent."""

    model: str
    messages: tuple[Message, ...]
    response_format: _Format
    temperature: float = 0
    # Some models think at length first, and can loop without ever answering.
    reasoning_effort: str = "none"
    max_tokens: int = MAX_ANSWER_TOKENS
    stream: bool = False


class _Choice(BaseModel):
    message: Message


class _Tokens(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0


class _Answer(BaseModel):
    choices: tuple[_Choice, ...]
    usage: _Tokens = _Tokens()


class LmStudioProvider:
    """The address must be your own. Ends in /v1, as LM Studio shows it."""

    def __init__(
        self,
        url: HttpUrl,
        model: str,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self._url = check_local_address(url)
        self._model = model
        self._transport = transport

    @property
    def model(self) -> str:
        return self._model

    @property
    def price(self) -> None:
        return None

    async def complete(self, prompt: Prompt) -> Reply:
        shape = json_shape(prompt)
        request = _Request(
            model=self._model,
            messages=(
                Message(role="system", content=instructions(prompt)),
                Message(role="user", content=prompt.passages()),
            ),
            response_format=_Format(
                json_schema={"name": "answer", "strict": True, "schema": shape}
            ),
        )
        async with ollama_client(self._url, TIMEOUT, self._transport) as client:
            response = await post(client, "chat/completions", request)
        if response.status_code in TRY_LATER:
            raise ModelUnavailableError
        response.raise_for_status()
        answer = _Answer.model_validate_json(response.content)
        usage = Usage(
            input_tokens=answer.usage.prompt_tokens,
            output_tokens=answer.usage.completion_tokens,
        )
        return Reply(answer=answer.choices[0].message.content, usage=usage)


class _EmbedRequest(BaseModel):
    model: str
    input: tuple[str, ...]


class _Vector(BaseModel):
    index: int
    embedding: tuple[float, ...]


class _EmbedAnswer(BaseModel):
    data: tuple[_Vector, ...]
    usage: _Tokens = _Tokens()


class LmStudioEmbedder:
    """The address must be your own, as for the provider."""

    def __init__(
        self,
        url: HttpUrl,
        model: str,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self._url = check_local_address(url)
        self._model = model
        self._transport = transport

    @property
    def model(self) -> str:
        return self._model

    async def embed(self, texts: tuple[str, ...]) -> Vectors:
        request = _EmbedRequest(model=self._model, input=texts)
        async with ollama_client(self._url, TIMEOUT, self._transport) as client:
            response = await post(client, "embeddings", request)
        if response.status_code in TRY_LATER:
            raise ModelUnavailableError
        response.raise_for_status()
        answer = _EmbedAnswer.model_validate_json(response.content)
        ordered = sorted(answer.data, key=lambda vector: vector.index)
        return Vectors(
            vectors=tuple(vector.embedding for vector in ordered),
            usage=Usage(input_tokens=answer.usage.prompt_tokens),
        )
