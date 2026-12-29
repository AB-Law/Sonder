"""The real models that can be scored, and what a run of one used.

`lmstudio` and `openai` are for comparing models. They only ever receive the
made-up sample notes, in a throwaway database.
"""

import argparse
import sys
import time
from pathlib import Path

from pydantic import HttpUrl, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from sonder.ai_gateway.service import (
    DEFAULT_CLOUD_MODELS,
    CloudProvider,
    Company,
    Embedder,
    NoKeyError,
    OllamaEmbedder,
    OpenAiStyleEmbedder,
    OpenAiStyleProvider,
    Price,
    Prompt,
    Provider,
    Reply,
    UnpricedModelError,
    local_model,
    prices_of,
)
from sonder.settings import Settings

LOCAL = "local"
LMSTUDIO = "lmstudio"
OPENAI = "openai"
REAL = (LOCAL, LMSTUDIO, OPENAI)

LMSTUDIO_URL = "http://localhost:1234/v1"
KEY_NAME = "OPENAI_API_KEY"
# The file in the repository's top folder, which git ignores.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
MILLION = 1_000_000


def add_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--name", help=f"the model, for {LMSTUDIO!r} or {OPENAI!r}")
    parser.add_argument(
        "--url", default=LMSTUDIO_URL, help="where LM Studio's server is"
    )
    parser.add_argument(
        "--embed-name", help="bge-m3 in LM Studio, by its name there, not Ollama's"
    )


class Measured:
    """A provider that counts its calls, tokens and time, and shows progress."""

    def __init__(self, provider: Provider) -> None:
        self._provider = provider
        self.calls = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.seconds = 0.0
        self.empty = 0
        self.unreadable = 0

    @property
    def model(self) -> str:
        return self._provider.model

    @property
    def price(self) -> Price | None:
        return self._provider.price

    async def complete(self, prompt: Prompt) -> Reply:
        started = time.monotonic()
        reply = await self._provider.complete(prompt)
        took = time.monotonic() - started
        self.calls += 1
        self.seconds += took
        self.input_tokens += reply.usage.input_tokens
        self.output_tokens += reply.usage.output_tokens
        print(f"call {self.calls}: {took:.0f} s", file=sys.stderr, flush=True)
        self._check(prompt, reply.answer)
        return reply

    def _check(self, prompt: Prompt, answer: str) -> None:
        """Counts answers that are no use, which the score cannot tell apart."""
        if not answer.strip():
            self.empty += 1
            return
        try:
            prompt.shape.model_validate_json(answer)
        except ValidationError:
            self.unreadable += 1

    def used(self) -> str:
        line = (
            f"{self.model}: {self.calls} calls, {self.input_tokens} tokens in, "
            f"{self.output_tokens} out, {self.seconds / 60:.1f} minutes "
            f"({self.seconds / max(self.calls, 1):.1f} s a call), "
            f"{self.empty} empty answers, {self.unreadable} cut off or malformed"
        )
        if self.price is None:
            return line
        cost = self.price.cost(self.input_tokens, self.output_tokens)
        return f"{line}, about ${cost / MILLION:.4f}"


def chosen(choice: str, name: str | None, url: str) -> Measured:
    """Raises a GatewayError if it cannot be set up."""
    if choice == LMSTUDIO:
        if not name:
            raise SystemExit(f"--model {LMSTUDIO} needs --name")
        return Measured(OpenAiStyleProvider(HttpUrl(url), name))
    if choice == OPENAI:
        model = name or DEFAULT_CLOUD_MODELS[Company.OPENAI]
        if prices_of(model) is None:
            raise UnpricedModelError
        return Measured(CloudProvider(Company.OPENAI, model, openai_key()))
    # The model's name and address come from your own settings.
    return Measured(local_model(Settings()))


def embedder_for(name: str | None, url: str) -> Embedder:
    """Ollama's bge-m3, unless a model in LM Studio is named."""
    if name:
        return OpenAiStyleEmbedder(HttpUrl(url), name)
    return OllamaEmbedder(Settings().ollama_url)


def openai_key(env_file: Path = ENV_FILE) -> SecretStr:
    """From the environment, or else the .env file. Never printed."""

    class Keys(BaseSettings):
        model_config = SettingsConfigDict(
            env_file=env_file, extra="ignore", env_ignore_empty=True
        )

        openai_api_key: SecretStr = SecretStr("")

    key = Keys().openai_api_key
    if not key.get_secret_value():
        print(f"Put {KEY_NAME}=... in {env_file}", file=sys.stderr)
        raise NoKeyError
    return key
