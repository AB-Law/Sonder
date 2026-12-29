"""A server that takes Anthropic-style messages."""

import httpx2
from pydantic import BaseModel, HttpUrl

from sonder.ai_gateway.ollama_messages import Message
from sonder.ai_gateway.providers import (
    LOCAL_ANSWER_TOKENS,
    Prompt,
    Reply,
    instructions,
    without_fences,
)
from sonder.ai_gateway.schemas import THINKING_OFF, Usage
from sonder.ai_gateway.server_calls import checked, send
from sonder.ai_gateway.servers import Access

VERSION = "2023-06-01"


class _Thinking(BaseModel):
    type: str


class _Output(BaseModel):
    effort: str


class _Request(BaseModel):
    model: str
    system: str
    messages: tuple[Message, ...]
    thinking: _Thinking
    output_config: _Output | None = None
    max_tokens: int = LOCAL_ANSWER_TOKENS


class _Block(BaseModel):
    type: str
    text: str = ""


class _Tokens(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0


class _Answer(BaseModel):
    content: tuple[_Block, ...]
    usage: _Tokens = _Tokens()


class AnthropicStyleProvider:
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
        self._thinking = access.thinking
        self._transport = transport

    @property
    def model(self) -> str:
        return self._model

    @property
    def price(self) -> None:
        return None

    async def complete(self, prompt: Prompt) -> Reply:
        off = self._thinking == THINKING_OFF
        request = _Request(
            model=self._model,
            system=instructions(prompt),
            messages=(Message(role="user", content=prompt.passages()),),
            thinking=_Thinking(type="disabled" if off else "adaptive"),
            output_config=None if off else _Output(effort=self._thinking),
        )
        headers = {"anthropic-version": VERSION}
        if self._key is not None:
            headers["x-api-key"] = self._key.get_secret_value()
        content = await send(
            self._url, "v1/messages", request, headers, self._transport
        )
        answer = _Answer.model_validate_json(content)
        text = "".join(block.text for block in answer.content if block.type == "text")
        usage = Usage(
            input_tokens=answer.usage.input_tokens,
            output_tokens=answer.usage.output_tokens,
        )
        return Reply(answer=without_fences(text), usage=usage)
