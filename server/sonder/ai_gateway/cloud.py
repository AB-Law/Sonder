"""A model run by Anthropic or OpenAI, called with your own key."""

import logging
from collections.abc import Generator
from contextlib import contextmanager

import anthropic
import httpx2
import openai
from pydantic import JsonValue, SecretStr, TypeAdapter
from pydantic_ai.direct import model_request
from pydantic_ai.exceptions import ModelAPIError, ModelHTTPError
from pydantic_ai.messages import ModelRequest
from pydantic_ai.models import Model, ModelRequestParameters
from pydantic_ai.models.anthropic import AnthropicModel
from pydantic_ai.models.openai import OpenAIResponsesModel, OpenAIResponsesModelSettings
from pydantic_ai.output import OutputObjectDefinition
from pydantic_ai.providers.anthropic import AnthropicProvider
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.settings import ModelSettings

from sonder.ai_gateway.prices import MAX_ANSWER_TOKENS, PRICES, Price
from sonder.ai_gateway.providers import PASSAGES_ARE_DATA, Prompt, Reply
from sonder.ai_gateway.schemas import (
    Company,
    KeyCheckResult,
    KeyRejectedError,
    ModelTimeoutError,
    ModelUnavailableError,
    Usage,
)

# Fixed here, so that no environment variable can send text somewhere else.
ADDRESSES = {
    Company.ANTHROPIC: "https://api.anthropic.com",
    Company.OPENAI: "https://api.openai.com/v1",
}
TIMEOUT = httpx2.Timeout(600, connect=10)
REJECTED_KEY = frozenset({401, 403})
NOT_FOUND = 404
BUSY = 429
SERVER_ERRORS = 500

# At debug level these libraries log whole requests, which hold note text.
for _name in ("anthropic", "openai"):
    logging.getLogger(_name).setLevel(logging.INFO)

_JSON_OBJECT = TypeAdapter(dict[str, JsonValue])


class CloudProvider:
    """One company's model. The key stays wrapped, so it is never printed."""

    def __init__(
        self,
        company: Company,
        model: str,
        key: SecretStr,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self._company = company
        self._model = model
        self._key = key
        self._transport = transport

    @property
    def model(self) -> str:
        return self._model

    @property
    def price(self) -> Price | None:
        return PRICES.get(self._model)

    async def complete(self, prompt: Prompt) -> Reply:
        async with self._http() as http:
            with _plain_errors():
                return await self._ask(http, prompt)

    async def check_key(self) -> KeyCheckResult:
        """Looks the model up with the key. No note text is sent."""
        try:
            async with self._http() as http:
                if self._company is Company.ANTHROPIC:
                    await self._anthropic(http).models.retrieve(self._model)
                else:
                    await self._openai(http).models.retrieve(self._model)
        except (anthropic.APIConnectionError, openai.APIConnectionError):
            return KeyCheckResult.UNREACHABLE
        except (anthropic.APIStatusError, openai.APIStatusError) as error:
            return _check_result(error.status_code)
        return KeyCheckResult.WORKS

    def _http(self) -> httpx2.AsyncClient:
        return httpx2.AsyncClient(timeout=TIMEOUT, transport=self._transport)

    # No retries: the job queue retries, and each try may cost money.
    def _anthropic(self, http: httpx2.AsyncClient) -> anthropic.AsyncAnthropic:
        return anthropic.AsyncAnthropic(
            api_key=self._key.get_secret_value(),
            base_url=ADDRESSES[Company.ANTHROPIC],
            http_client=http,
            max_retries=0,
        )

    def _openai(self, http: httpx2.AsyncClient) -> openai.AsyncOpenAI:
        return openai.AsyncOpenAI(
            api_key=self._key.get_secret_value(),
            base_url=ADDRESSES[Company.OPENAI],
            http_client=http,
            max_retries=0,
        )

    def _request(self, http: httpx2.AsyncClient) -> tuple[Model, ModelSettings]:
        if self._company is Company.ANTHROPIC:
            provider = AnthropicProvider(anthropic_client=self._anthropic(http))
            settings = ModelSettings(max_tokens=MAX_ANSWER_TOKENS)
            return AnthropicModel(self._model, provider=provider), settings
        provider = OpenAIProvider(openai_client=self._openai(http))
        # Otherwise OpenAI keeps each request and answer for later reading.
        stored_nowhere = OpenAIResponsesModelSettings(
            max_tokens=MAX_ANSWER_TOKENS, openai_store=False
        )
        return OpenAIResponsesModel(self._model, provider=provider), stored_nowhere

    async def _ask(self, http: httpx2.AsyncClient, prompt: Prompt) -> Reply:
        model, settings = self._request(http)
        shape = _JSON_OBJECT.validate_python(prompt.shape.model_json_schema())
        response = await model_request(
            model,
            [
                ModelRequest.user_text_prompt(
                    prompt.passages(),
                    instructions=f"Task: {prompt.task}. {PASSAGES_ARE_DATA}",
                )
            ],
            model_settings=settings,
            model_request_parameters=ModelRequestParameters(
                output_mode="native",
                output_object=OutputObjectDefinition(json_schema=shape, name="answer"),
                allow_text_output=True,
            ),
            instrument=False,
        )
        usage = Usage(
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )
        return Reply(answer=response.text or "", usage=usage)


@contextmanager
def _plain_errors() -> Generator[None]:
    """Turns a company's error into one of ours, without its words."""
    try:
        yield
    except ModelHTTPError as error:
        if error.status_code in REJECTED_KEY:
            raise KeyRejectedError from None
        if error.status_code == BUSY or error.status_code >= SERVER_ERRORS:
            raise ModelUnavailableError from None
        raise
    except ModelAPIError as error:
        # No reply at all: the network is down or the request timed out.
        timeouts = (anthropic.APITimeoutError, openai.APITimeoutError)
        if isinstance(error.__cause__, timeouts):
            raise ModelTimeoutError from None
        raise ModelUnavailableError from None


def _check_result(status: int) -> KeyCheckResult:
    if status in REJECTED_KEY:
        return KeyCheckResult.REJECTED
    if status == NOT_FOUND:
        return KeyCheckResult.NO_SUCH_MODEL
    if status == BUSY or status >= SERVER_ERRORS:
        return KeyCheckResult.UNREACHABLE
    return KeyCheckResult.FAILED
