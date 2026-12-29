"""What the settings screen is told about the local model. No text is sent."""

import asyncio

import httpx2
import pytest
from pydantic import HttpUrl

from sonder.ai_gateway.service import LocalState, OllamaProvider


@pytest.mark.parametrize(
    ("status", "body", "state"),
    [
        (200, {}, LocalState.RUNNING),
        (404, {}, LocalState.NO_MODEL),
        (500, {}, LocalState.OFF),
        (200, {"remote_host": "https://ollama.com"}, LocalState.NOT_LOCAL),
    ],
)
def test_the_state_follows_what_ollama_says(
    status: int, body: dict[str, str], state: LocalState
) -> None:
    transport = httpx2.MockTransport(lambda _: httpx2.Response(status, json=body))
    provider = OllamaProvider(HttpUrl("http://localhost:1"), "gemma4:12b", transport)

    assert asyncio.run(provider.state()) is state


@pytest.mark.parametrize("error", [httpx2.ConnectError, httpx2.ReadTimeout])
def test_no_answer_means_off(error: type[httpx2.TransportError]) -> None:
    def fail(request: httpx2.Request) -> httpx2.Response:
        raise error("no answer", request=request)

    provider = OllamaProvider(
        HttpUrl("http://localhost:1"), "gemma4:12b", httpx2.MockTransport(fail)
    )

    assert asyncio.run(provider.state()) is LocalState.OFF
