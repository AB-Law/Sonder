"""One model server someone chose: what it is, and the models it gives.

Ollama can say where a model runs, so it is checked. Other programs cannot, so
private text goes to them only once you say the model is on your computer.
"""

import httpx2
from pydantic import BaseModel, SecretStr, ValidationError

from sonder.ai_gateway.anthropic_style import AnthropicStyleProvider
from sonder.ai_gateway.local_models import EMBEDDING_MODEL
from sonder.ai_gateway.ollama import STATUS_TIMEOUT, OllamaProvider, ollama_client
from sonder.ai_gateway.ollama_embedder import OllamaEmbedder
from sonder.ai_gateway.openai_style import OpenAiStyleEmbedder, OpenAiStyleProvider
from sonder.ai_gateway.providers import Embedder, Provider
from sonder.ai_gateway.schemas import (
    LocalState,
    MessageType,
    ModelUnavailableError,
    NotLocalModelError,
)
from sonder.ai_gateway.server_address import is_outside, plain, reached, read_address
from sonder.ai_gateway.server_calls import bearer, check_reply
from sonder.ai_gateway.servers import Access, Server

_STYLES = {
    MessageType.OPENAI: OpenAiStyleProvider,
    MessageType.ANTHROPIC: AnthropicStyleProvider,
}


class _Version(BaseModel):
    version: str


class _Model(BaseModel):
    id: str


class _Models(BaseModel):
    data: tuple[_Model, ...]


class OwnServer:
    """Raises BadAddressError. The transport is for tests."""

    def __init__(
        self,
        server: Server,
        key: SecretStr | None,
        host_alias: str,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        address = read_address(server.address)
        self._server = server
        self._key = key
        self.outside = is_outside(address)
        self._url = reached(address, host_alias)
        self._transport = transport

    async def is_ollama(self) -> bool:
        """Raises ModelUnavailableError when nothing answers."""
        if self.outside:
            return False
        response = await self._get("api/version")
        try:
            _Version.model_validate_json(response.content)
        except ValidationError:
            return False
        return True

    async def models(self) -> tuple[str, ...]:
        """Raises ModelUnavailableError or KeyRejectedError."""
        response = await self._get("v1/models")
        try:
            check_reply(response)
            found = _Models.model_validate_json(response.content)
        except (httpx2.HTTPStatusError, ValidationError):
            raise ModelUnavailableError from None
        return tuple(model.id for model in found.data)

    async def local_provider(self) -> Provider:
        """The model for private text. Raises ModelUnavailableError if not."""
        if self.outside:
            raise NotLocalModelError
        if await self.is_ollama():
            return self._ollama()
        if not self._server.confirmed:
            raise NotLocalModelError
        return self._styled()

    async def any_provider(self) -> Provider:
        """For a test that sends no note text, or text a cloud may read."""
        if self.outside or not await self.is_ollama():
            return self._styled()
        return self._ollama()

    def outside_provider(self) -> Provider | None:
        return self._styled() if self.outside else None

    async def embedder(self) -> Embedder | None:
        """None when this server has nothing private text may go to."""
        if self.outside:
            return None
        if await self.is_ollama():
            return OllamaEmbedder(self._url, self._transport)
        name = await self.search_model()
        if not name or not self._server.confirmed:
            return None
        return OpenAiStyleEmbedder(
            self._url, name, self._transport, key=self._key, name=EMBEDDING_MODEL
        )

    async def search_model(self) -> str:
        """LM Studio calls it "text-embedding-bge-m3", for one."""
        found = await self.models()
        return next((n for n in found if EMBEDDING_MODEL in n.lower()), "")

    async def state(self) -> tuple[LocalState, bool]:
        """Whether it can be used now, and whether it is Ollama. No text is sent."""
        if self.outside:
            return LocalState.OUTSIDE, False
        try:
            if await self.is_ollama():
                return await self._ollama().state(), True
            return await self._other_state(), False
        except NotLocalModelError:
            return LocalState.NOT_LOCAL, True
        except ModelUnavailableError:
            return LocalState.OFF, False

    async def _other_state(self) -> LocalState:
        if self._server.model not in await self.models():
            return LocalState.NO_MODEL
        confirmed = self._server.confirmed
        return LocalState.RUNNING if confirmed else LocalState.NOT_CONFIRMED

    def _ollama(self) -> OllamaProvider:
        return OllamaProvider(
            self._url,
            self._server.model,
            self._transport,
            thinking=self._server.thinking,
        )

    def _styled(self) -> Provider:
        return _STYLES[self._server.message_type](
            self._url,
            self._server.model,
            self._transport,
            Access(key=self._key, thinking=self._server.thinking, outside=self.outside),
        )

    async def _get(self, path: str) -> httpx2.Response:
        try:
            async with ollama_client(
                plain(self._url), STATUS_TIMEOUT, self._transport
            ) as client:
                return await client.get(path, headers=bearer(self._key))
        except httpx2.TransportError:
            raise ModelUnavailableError from None
