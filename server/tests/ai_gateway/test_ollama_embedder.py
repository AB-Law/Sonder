"""The Ollama embedder, against a pretend Ollama. No model and no network."""

import asyncio
from dataclasses import dataclass, field

import httpx2
import pytest
from pydantic import HttpUrl

from sonder.ai_gateway.ollama_messages import EmbedRequest
from sonder.ai_gateway.service import (
    ModelUnavailableError,
    NotLocalAddressError,
    NotLocalModelError,
    OllamaEmbedder,
    Usage,
    Vectors,
)

HERE = HttpUrl("http://localhost:11434")
ANSWERED = {"embeddings": [[0.5, -0.25]], "prompt_eval_count": 4}


@dataclass
class PretendOllama:
    show: httpx2.Response = field(
        default_factory=lambda: httpx2.Response(200, json={"details": {}})
    )
    reply: httpx2.Response = field(
        default_factory=lambda: httpx2.Response(200, json=ANSWERED)
    )
    requests: list[httpx2.Request] = field(default_factory=list[httpx2.Request])

    def answer(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        return self.show if request.url.path == "/api/show" else self.reply

    def embed(self) -> Vectors:
        embedder = OllamaEmbedder(HERE, httpx2.MockTransport(self.answer))
        return asyncio.run(embedder.embed(("Lunch with Asha",)))

    def paths(self) -> list[str]:
        return [request.url.path for request in self.requests]


def test_it_asks_the_local_model_without_silent_cutting() -> None:
    ollama = PretendOllama()

    found = ollama.embed()

    assert found == Vectors(vectors=((0.5, -0.25),), usage=Usage(input_tokens=4))
    sent = EmbedRequest.model_validate_json(ollama.requests[-1].content)
    assert sent.model == "bge-m3:local"
    assert sent.input == ("Lunch with Asha",)
    assert sent.truncate is False


@pytest.mark.parametrize("where", ["remote_host", "remote_model"])
def test_a_cloud_model_under_the_approved_name_gets_no_text(where: str) -> None:
    ollama = PretendOllama(show=httpx2.Response(200, json={where: "elsewhere"}))

    with pytest.raises(NotLocalModelError):
        ollama.embed()

    assert ollama.paths() == ["/api/show"]
    assert b"Asha" not in ollama.requests[0].content


@pytest.mark.parametrize("status", [404, 502, 503])
def test_a_missing_or_busy_model_makes_the_job_wait(status: int) -> None:
    with pytest.raises(ModelUnavailableError):
        PretendOllama(reply=httpx2.Response(status)).embed()


def test_text_that_is_too_long_is_an_error() -> None:
    with pytest.raises(httpx2.HTTPStatusError):
        PretendOllama(reply=httpx2.Response(400)).embed()


@pytest.mark.parametrize("model", ["bge-m3:cloud", "gemma4:12b", "nomic-embed-text"])
def test_only_the_approved_embedding_model_is_used(model: str) -> None:
    with pytest.raises(NotLocalModelError):
        OllamaEmbedder(HERE, model=model)


def test_an_address_on_the_internet_is_refused() -> None:
    with pytest.raises(NotLocalAddressError):
        OllamaEmbedder(HttpUrl("https://ollama.com"))
