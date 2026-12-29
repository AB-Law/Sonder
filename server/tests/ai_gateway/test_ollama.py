"""The Ollama provider, against a pretend Ollama. No model and no network."""

import asyncio
import json
from dataclasses import dataclass, field

import httpx2
import pytest
from pydantic import BaseModel, HttpUrl

from sonder.ai_gateway.ollama_messages import CONTEXT_TOKENS, ChatRequest
from sonder.ai_gateway.providers import LOCAL_ANSWER_TOKENS
from sonder.ai_gateway.service import (
    ModelUnavailableError,
    NotLocalModelError,
    OllamaProvider,
    Prompt,
    Reply,
    Usage,
)


class Names(BaseModel):
    names: list[str]


ANSWERED = {
    "message": {"role": "assistant", "content": '{"names": ["Asha"]}'},
    "prompt_eval_count": 12,
    "eval_count": 5,
}


@dataclass
class PretendOllama:
    show: httpx2.Response = field(
        default_factory=lambda: httpx2.Response(200, json={"details": {}})
    )
    chat: httpx2.Response = field(
        default_factory=lambda: httpx2.Response(200, json=ANSWERED)
    )
    requests: list[httpx2.Request] = field(default_factory=list[httpx2.Request])

    def answer(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        return self.show if request.url.path == "/api/show" else self.chat

    def ask(self, words: str = "Lunch with Asha") -> Reply:
        provider = OllamaProvider(
            HttpUrl("http://localhost:11434"),
            "gemma4:12b",
            httpx2.MockTransport(self.answer),
        )
        prompt = Prompt(task="find_people", texts=(words,), shape=Names)
        return asyncio.run(provider.complete(prompt))

    def paths(self) -> list[str]:
        return [request.url.path for request in self.requests]


def test_it_returns_the_answer_and_the_tokens_used() -> None:
    reply = PretendOllama().ask()

    assert reply.answer == '{"names": ["Asha"]}'
    assert reply.usage == Usage(input_tokens=12, output_tokens=5)


def test_it_asks_for_the_shape_without_cloud_or_silent_cutting() -> None:
    ollama = PretendOllama()
    ollama.ask()

    sent = ChatRequest.model_validate_json(ollama.requests[-1].content)
    assert sent.model == "gemma4:12b:local"
    assert sent.format == Names.model_json_schema()
    assert sent.options.num_ctx == CONTEXT_TOKENS
    assert (sent.think, sent.options.num_predict) == (False, LOCAL_ANSWER_TOKENS)
    assert (sent.stream, sent.truncate, sent.shift) == (False, False, False)
    assert json.loads(sent.messages[-1].content) == ["Lunch with Asha"]
    assert "Asha" not in sent.messages[0].content


@pytest.mark.parametrize("where", ["remote_host", "remote_model"])
def test_a_cloud_model_under_an_approved_name_gets_no_text(where: str) -> None:
    ollama = PretendOllama(show=httpx2.Response(200, json={where: "elsewhere"}))

    with pytest.raises(NotLocalModelError):
        ollama.ask()

    assert ollama.paths() == ["/api/show"]
    assert b"Asha" not in ollama.requests[0].content


@pytest.mark.parametrize("status", [403, 404, 500])
def test_if_the_model_cannot_be_checked_no_text_is_sent(status: int) -> None:
    ollama = PretendOllama(show=httpx2.Response(status))

    with pytest.raises(ModelUnavailableError):
        ollama.ask()

    assert ollama.paths() == ["/api/show"]


@pytest.mark.parametrize("status", [404, 502, 503])
def test_a_missing_or_busy_model_makes_the_job_wait(status: int) -> None:
    with pytest.raises(ModelUnavailableError):
        PretendOllama(chat=httpx2.Response(status)).ask()


@pytest.mark.parametrize("status", [307, 400, 500])
def test_any_other_refusal_is_a_failure(status: int) -> None:
    # A redirect is never followed: it could lead anywhere.
    moved = {"location": "https://example.com/api/chat"}
    ollama = PretendOllama(chat=httpx2.Response(status, headers=moved))

    with pytest.raises(httpx2.HTTPStatusError):
        ollama.ask()

    assert ollama.paths() == ["/api/show", "/api/chat"]
