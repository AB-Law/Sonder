"""Which models and addresses count as local. No database."""

import pytest
from pydantic import HttpUrl

from sonder.ai_gateway.service import (
    APPROVED_LOCAL_MODELS,
    DEFAULT_LOCAL_MODEL,
    NotLocalAddressError,
    NotLocalModelError,
    OllamaProvider,
    local_model,
)
from sonder.settings import Settings

HERE = HttpUrl("http://localhost:11434")


@pytest.mark.parametrize(
    "model",
    [
        "gpt-oss:120b-cloud",
        "gpt-oss:20b-cloud",
        "gemma4:cloud",
        "gemma4:12b-cloud",
        "gemma4",
        "gemma4:latest",
        "someone/gemma4:12b",
    ],
)
def test_priv_7_a_model_not_on_the_list_is_refused_as_not_local(model: str) -> None:
    with pytest.raises(NotLocalModelError, match="not local"):
        OllamaProvider(HERE, model)


def test_no_approved_model_is_a_cloud_one() -> None:
    assert DEFAULT_LOCAL_MODEL in APPROVED_LOCAL_MODELS
    assert not any(name.endswith("cloud") for name in APPROVED_LOCAL_MODELS)


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:11434",
        "http://127.0.0.1:11434",
        "http://[::1]:11434",
        "http://host.docker.internal:11434",
        "http://ollama:11434",
        "http://192.168.1.20:11434",
        "http://172.17.0.1:11434",
    ],
)
def test_your_own_computer_or_network_is_accepted(url: str) -> None:
    OllamaProvider(HttpUrl(url), DEFAULT_LOCAL_MODEL)


@pytest.mark.parametrize(
    "url",
    [
        "https://ollama.com",
        "http://models.example.com:11434",
        "http://8.8.8.8:11434",
        "http://localhost.example.com",
        "http://localhost@example.com",
    ],
)
def test_an_address_on_the_internet_is_refused(url: str) -> None:
    with pytest.raises(NotLocalAddressError):
        OllamaProvider(HttpUrl(url), DEFAULT_LOCAL_MODEL)


@pytest.mark.parametrize(
    ("named", "used"), [("", "gemma4:12b"), ("gpt-oss:20b", "gpt-oss:20b")]
)
def test_the_settings_choose_the_model(named: str, used: str) -> None:
    assert local_model(Settings(ollama_model=named)).model == used
