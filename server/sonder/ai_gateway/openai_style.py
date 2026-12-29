"""A server that takes OpenAI-style messages: LM Studio and many others."""

import httpx2
from pydantic import BaseModel, HttpUrl, JsonValue, SecretStr

from sonder.ai_gateway.ollama_messages import Message
from sonder.ai_gateway.providers import (
    LOCAL_ANSWER_TOKENS,
    Prompt,
    Reply,
    Vectors,
    instructions,
    json_shape,
    without_fences,
)
from sonder.ai_gateway.schemas import THINKING_OFF, Usage
from sonder.ai_gateway.server_calls import bearer, checked, send
from sonder.ai_gateway.servers import Access


class _Format(BaseModel):
    type: str = "json_schema"
    json_schema: dict[str, JsonValue]


class _Request(BaseModel):
    """The parts of the OpenAI-style web API that are sent."""

    model: str
    messages: tuple[Message, ...]
    response_format: _Format
    temperature: float = 0
    # "none" stops a model thinking at length, or looping without an answer.
    reasoning_effort: str = "none"
    max_tokens: int = LOCAL_ANSWER_TOKENS
    stream: bool = False


class _Choice(BaseModel):
    message: Message


class _Tokens(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0


class _Answer(BaseModel):
    choices: tuple[_Choice, ...]
    usage: _Tokens = _Tokens()


class OpenAiStyleProvider:
    """A server outside your own computer must be named as one."""

    def __init__(
        self,
        url: HttpUrl,
        model: str,
        transport: httpx2.AsyncBaseTransport | None = None,
        access: Access | None = None,
    ) -> None:
        access = access or Access()
        self._url, self._model = checked(url, model, outside=access.outside)
        self._key = access.key
        self._effort = "none" if access.thinking == THINKING_OFF else access.thinking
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
            reasoning_effort=self._effort,
        )
        content = await send(
            self._url,
            "v1/chat/completions",
            request,
            bearer(self._key),
            self._transport,
        )
        answer = _Answer.model_validate_json(content)
        usage = Usage(
            input_tokens=answer.usage.prompt_tokens,
            output_tokens=answer.usage.completion_tokens,
        )
        text = without_fences(answer.choices[0].message.content)
        return Reply(answer=text, usage=usage)


class _EmbedRequest(BaseModel):
    model: str
    input: tuple[str, ...]


class _Vector(BaseModel):
    index: int
    embedding: tuple[float, ...]


class _EmbedAnswer(BaseModel):
    data: tuple[_Vector, ...]
    usage: _Tokens = _Tokens()


class OpenAiStyleEmbedder:
    """Only ever on your own computer. `name` is what the numbers are kept as."""

    def __init__(
        self,
        url: HttpUrl,
        model: str,
        transport: httpx2.AsyncBaseTransport | None = None,
        *,
        key: SecretStr | None = None,
        name: str = "",
    ) -> None:
        self._url, self._model = checked(url, model, outside=False)
        self._name = name or model
        self._key = key
        self._transport = transport

    @property
    def model(self) -> str:
        return self._name

    async def embed(self, texts: tuple[str, ...]) -> Vectors:
        request = _EmbedRequest(model=self._model, input=texts)
        content = await send(
            self._url, "v1/embeddings", request, bearer(self._key), self._transport
        )
        answer = _EmbedAnswer.model_validate_json(content)
        ordered = sorted(answer.data, key=lambda vector: vector.index)
        return Vectors(
            vectors=tuple(vector.embedding for vector in ordered),
            usage=Usage(input_tokens=answer.usage.prompt_tokens),
        )
