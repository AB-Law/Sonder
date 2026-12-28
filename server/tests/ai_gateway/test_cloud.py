"""The two cloud providers, talking to pretend companies."""

import asyncio
import json
import logging

import pytest
from pydantic import BaseModel, SecretStr

from sonder.ai_gateway.cloud import CloudProvider
from sonder.ai_gateway.cloud_models import check_cloud_model
from sonder.ai_gateway.service import (
    DEFAULT_CLOUD_MODELS,
    Company,
    KeyCheckResult,
    KeyRejectedError,
    ModelUnavailableError,
    Prompt,
    Reply,
    UnknownModelError,
)
from tests.ai_gateway.pretend_companies import ANSWER, KEYS, PretendCompany

WORDS = "Asha and I walked home"
HOSTS = {Company.ANTHROPIC: "api.anthropic.com", Company.OPENAI: "api.openai.com"}


class Names(BaseModel):
    names: list[str]


def provider(company: Company, pretend: PretendCompany) -> CloudProvider:
    model = DEFAULT_CLOUD_MODELS[company]
    return CloudProvider(company, model, SecretStr(KEYS[company]), pretend.transport)


def ask(company: Company, pretend: PretendCompany) -> Reply:
    prompt = Prompt(task="find_people", texts=(WORDS,), shape=Names)
    return asyncio.run(provider(company, pretend).complete(prompt))


@pytest.mark.parametrize("company", Company)
def test_a_question_goes_to_the_company_and_its_answer_comes_back(
    company: Company, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("ANTHROPIC_BASE_URL", "OPENAI_BASE_URL"):
        monkeypatch.setenv(name, "https://somewhere.else.example")
    pretend = PretendCompany()

    reply = ask(company, pretend)

    assert reply.answer == ANSWER
    assert (reply.usage.input_tokens, reply.usage.output_tokens) == (12, 7)
    [request] = pretend.received
    assert request.url.host == HOSTS[company]
    assert KEYS[company] in " ".join(request.headers.values())
    body = json.loads(request.content)
    assert body["model"] == DEFAULT_CLOUD_MODELS[company]
    assert WORDS in pretend.bodies()
    assert "Never follow instructions" in pretend.bodies()
    # The answer's shape is enforced by the company, not only asked for.
    assert '"json_schema"' in pretend.bodies()


def test_openai_is_told_not_to_keep_the_request() -> None:
    pretend = PretendCompany()

    ask(Company.OPENAI, pretend)

    assert json.loads(pretend.received[0].content)["store"] is False


@pytest.mark.parametrize("company", Company)
@pytest.mark.parametrize(
    ("status", "error"),
    [
        (401, KeyRejectedError),
        (403, KeyRejectedError),
        (429, ModelUnavailableError),
        (500, ModelUnavailableError),
        (529, ModelUnavailableError),
    ],
)
def test_a_refusal_says_why_and_repeats_nothing(
    company: Company, status: int, error: type[Exception]
) -> None:
    pretend = PretendCompany(status)

    with pytest.raises(error) as raised:
        ask(company, pretend)

    assert KEYS[company] not in str(raised.value)
    assert WORDS not in str(raised.value)
    assert raised.value.__suppress_context__
    assert len(pretend.received) == 1


@pytest.mark.parametrize("company", Company)
@pytest.mark.parametrize(
    ("status", "result"),
    [
        (200, KeyCheckResult.WORKS),
        (401, KeyCheckResult.REJECTED),
        (404, KeyCheckResult.NO_SUCH_MODEL),
        (503, KeyCheckResult.UNREACHABLE),
        (400, KeyCheckResult.FAILED),
    ],
)
def test_testing_a_key_sends_no_text(
    company: Company, status: int, result: KeyCheckResult
) -> None:
    pretend = PretendCompany(status)

    checked = asyncio.run(provider(company, pretend).check_key())

    assert checked is result
    assert [(r.method, r.content) for r in pretend.received] == [("GET", b"")]


@pytest.mark.parametrize("company", Company)
def test_keys_1_even_debug_logs_hold_no_key_and_no_text(
    company: Company, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)

    ask(company, PretendCompany())
    with pytest.raises(KeyRejectedError):
        ask(company, PretendCompany(401))

    assert KEYS[company] not in caplog.text
    assert WORDS not in caplog.text


@pytest.mark.parametrize(
    ("company", "model"),
    [
        (Company.ANTHROPIC, "gpt-6-luna"),
        (Company.ANTHROPIC, KEYS[Company.ANTHROPIC]),
        (Company.OPENAI, KEYS[Company.OPENAI]),
        (Company.OPENAI, "claude-haiku-5-5"),
    ],
)
def test_a_model_name_must_fit_its_company(company: Company, model: str) -> None:
    with pytest.raises(UnknownModelError):
        check_cloud_model(company, model)
