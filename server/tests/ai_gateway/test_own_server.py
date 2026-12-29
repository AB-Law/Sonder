"""A chosen model server: what it is, and whether private text may go to it."""

import asyncio
import json
from dataclasses import dataclass, field

import httpx2
import pytest
from pydantic import BaseModel, HttpUrl, SecretStr

from sonder.ai_gateway.own_server import OwnServer
from sonder.ai_gateway.providers import Prompt
from sonder.ai_gateway.schemas import (
    BadAddressError,
    LocalState,
    MessageType,
    NotLocalModelError,
)
from sonder.ai_gateway.server_address import reached, read_address
from sonder.ai_gateway.servers import Server

ANSWER = '{"names": ["Asha"]}'


class Names(BaseModel):
    names: list[str]


@dataclass
class Pretend:
    """LM Studio, which answers 200 with an error to what it does not know."""

    ollama: bool = False
    requests: list[httpx2.Request] = field(default_factory=list[httpx2.Request])

    def answer(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        replies: dict[str, object] = {
            "/v1/models": {"data": [{"id": "a/model"}, {"id": "text-bge-m3"}]},
            "/v1/chat/completions": {
                "choices": [{"message": {"role": "assistant", "content": ANSWER}}]
            },
            "/v1/messages": {
                "content": [{"type": "text", "text": f"```json\n{ANSWER}\n```"}]
            },
        }
        if self.ollama:
            replies["/api/version"] = {"version": "0.9.0"}
        unknown = {"error": "Unexpected endpoint"}
        return httpx2.Response(200, json=replies.get(request.url.path, unknown))

    def server(
        self,
        address: str = "http://localhost:1234",
        message_type: MessageType = MessageType.OPENAI,
        *,
        confirmed: bool = False,
        thinking: str = "off",
    ) -> OwnServer:
        chosen = Server(
            address=address,
            message_type=message_type,
            model="a/model",
            thinking=thinking,
            confirmed=confirmed,
        )
        transport = httpx2.MockTransport(self.answer)
        return OwnServer(chosen, SecretStr("secret"), "", transport)


def _ask(server: OwnServer) -> str:
    async def ask() -> str:
        provider = await server.local_provider()
        prompt = Prompt(task="find_people", texts=("Lunch with Asha",), shape=Names)
        return (await provider.complete(prompt)).answer

    return asyncio.run(ask())


def test_a_server_sonder_cannot_check_gets_no_text_until_confirmed() -> None:
    pretend = Pretend()

    with pytest.raises(NotLocalModelError):
        _ask(pretend.server())

    assert all(b"Asha" not in request.content for request in pretend.requests)
    state = asyncio.run(pretend.server().state())
    assert state == (LocalState.NOT_CONFIRMED, False)


@pytest.mark.parametrize(
    ("message_type", "path"),
    [
        (MessageType.OPENAI, "/v1/chat/completions"),
        (MessageType.ANTHROPIC, "/v1/messages"),
    ],
)
def test_a_confirmed_server_is_asked_in_its_message_type(
    message_type: MessageType, path: str
) -> None:
    pretend = Pretend()

    answer = _ask(pretend.server(message_type=message_type, confirmed=True))

    assert Names.model_validate_json(answer).names == ["Asha"]
    assert pretend.requests[-1].url.path == path


@pytest.mark.parametrize(
    ("thinking", "openai", "anthropic"),
    [("off", "none", "disabled"), ("minimal", "minimal", "adaptive")],
)
def test_thinking_is_sent_as_each_message_type_names_it(
    thinking: str, openai: str, anthropic: str
) -> None:
    pretend = Pretend()

    _ask(pretend.server(confirmed=True, thinking=thinking))
    first = json.loads(pretend.requests[-1].content)
    other = pretend.server(
        message_type=MessageType.ANTHROPIC, confirmed=True, thinking=thinking
    )
    _ask(other)
    second = json.loads(pretend.requests[-1].content)

    assert first["reasoning_effort"] == openai
    assert second["thinking"] == {"type": anthropic}


def test_an_outside_server_is_never_the_local_model() -> None:
    pretend = Pretend()
    server = pretend.server("https://models.example.com/v1", confirmed=True)

    with pytest.raises(NotLocalModelError):
        _ask(server)

    assert asyncio.run(server.embedder()) is None
    assert server.outside_provider() is not None
    assert pretend.requests == []


def test_search_uses_bge_m3_under_any_name_once_confirmed() -> None:
    assert asyncio.run(Pretend().server().embedder()) is None
    embedder = asyncio.run(Pretend().server(confirmed=True).embedder())

    assert embedder is not None
    assert embedder.model == "bge-m3"


@pytest.mark.parametrize(
    "address",
    [
        "http://models.example.com",
        "ftp://localhost",
        "http://user:word@localhost",
        "http://localhost/?key=1",
        "not an address",
    ],
)
def test_an_address_that_cannot_be_used_is_refused(address: str) -> None:
    with pytest.raises(BadAddressError):
        read_address(address)


def test_localhost_means_the_computer_from_inside_docker() -> None:
    url = reached(HttpUrl("http://localhost:1234"), "host.docker.internal")

    assert str(url) == "http://host.docker.internal:1234/"
