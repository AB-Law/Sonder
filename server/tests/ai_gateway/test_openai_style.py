"""The OpenAI-style provider, against a pretend server. No model and no network."""

import asyncio
import json

import httpx2
import pytest
from pydantic import BaseModel, HttpUrl

from sonder.ai_gateway.service import (
    ModelUnavailableError,
    NotLocalAddressError,
    OpenAiStyleEmbedder,
    OpenAiStyleProvider,
    Prompt,
    Reply,
    Usage,
)


class Names(BaseModel):
    names: list[str]


ANSWERED = {
    "choices": [{"message": {"role": "assistant", "content": '{"names": ["Asha"]}'}}],
    "usage": {"prompt_tokens": 12, "completion_tokens": 5},
}


def ask(response: httpx2.Response, sent: list[httpx2.Request]) -> Reply:
    def answer(request: httpx2.Request) -> httpx2.Response:
        sent.append(request)
        return response

    provider = OpenAiStyleProvider(
        HttpUrl("http://localhost:1234/v1"), "a/model", httpx2.MockTransport(answer)
    )
    prompt = Prompt(task="find_people", texts=("Lunch with Asha",), shape=Names)
    return asyncio.run(provider.complete(prompt))


def test_it_asks_for_the_shape_and_returns_the_answer() -> None:
    sent: list[httpx2.Request] = []

    reply = ask(httpx2.Response(200, json=ANSWERED), sent)

    assert reply.answer == '{"names": ["Asha"]}'
    assert reply.usage == Usage(input_tokens=12, output_tokens=5)
    assert sent[0].url.path == "/v1/chat/completions"
    body = json.loads(sent[0].content)
    assert body["response_format"]["json_schema"]["schema"] == Names.model_json_schema()
    assert json.loads(body["messages"][-1]["content"]) == ["Lunch with Asha"]
    assert body["reasoning_effort"] == "none"
    assert body["max_tokens"] > 0


def test_a_busy_server_means_try_later() -> None:
    with pytest.raises(ModelUnavailableError):
        ask(httpx2.Response(503), [])


def test_an_address_elsewhere_is_refused() -> None:
    with pytest.raises(NotLocalAddressError):
        OpenAiStyleProvider(HttpUrl("https://example.com/v1"), "a/model")


def test_vectors_come_back_in_the_order_the_texts_were_sent() -> None:
    answer = {
        "data": [
            {"index": 1, "embedding": [0.0, 1.0]},
            {"index": 0, "embedding": [1.0, 0.0]},
        ],
        "usage": {"prompt_tokens": 4},
    }
    embedder = OpenAiStyleEmbedder(
        HttpUrl("http://localhost:1234/v1"),
        "a/bge-m3",
        httpx2.MockTransport(lambda _: httpx2.Response(200, json=answer)),
    )

    made = asyncio.run(embedder.embed(("one", "two")))

    assert made.vectors == ((1.0, 0.0), (0.0, 1.0))
    assert made.usage == Usage(input_tokens=4)
