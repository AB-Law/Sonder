"""Which local model an account chose, and whether it can be used now."""

import httpx2

from sonder.accounts.service import AccountId
from sonder.ai_gateway import setting_repository as repository
from sonder.ai_gateway.local_models import APPROVED_LOCAL_MODELS, DEFAULT_LOCAL_MODEL
from sonder.ai_gateway.ollama import OllamaProvider
from sonder.ai_gateway.ollama_embedder import OllamaEmbedder
from sonder.ai_gateway.schemas import (
    LocalState,
    LocalStatus,
    ModelUnavailableError,
    UnknownModelError,
)
from sonder.database.service import Database
from sonder.settings import Settings


class LocalSettings:
    """The transport is for tests, which talk to a pretend Ollama."""

    def __init__(
        self,
        database: Database,
        settings: Settings,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self._database = database
        self._settings = settings
        self._transport = transport

    async def status(self, owner: AccountId) -> LocalStatus:
        model = await self._chosen(owner)
        try:
            state = await self._provider(model).state()
        except ModelUnavailableError:
            # The provider refuses an address or a model that is not your own.
            state = LocalState.NOT_LOCAL
        return LocalStatus(
            model=model, models=tuple(sorted(APPROVED_LOCAL_MODELS)), state=state
        )

    async def choose(self, owner: AccountId, model: str) -> LocalStatus:
        """Raises UnknownModelError for a model that is not approved."""
        if model not in APPROVED_LOCAL_MODELS:
            raise UnknownModelError
        async with self._database.transaction() as session:
            await repository.choose_local(session, owner, model)
        return await self.status(owner)

    async def local_model(self, owner: AccountId) -> OllamaProvider:
        """The model to read with. Raises a NotLocal error if it is not yours."""
        return self._provider(await self._chosen(owner))

    def embedder(self) -> OllamaEmbedder:
        """The same for every account. Raises a NotLocal error."""
        return OllamaEmbedder(self._settings.ollama_url, self._transport)

    async def _chosen(self, owner: AccountId) -> str:
        """The account's choice, else the computer's setting, else the default."""
        async with self._database.transaction() as session:
            chosen = await repository.local_model(session, owner)
        return chosen or self._settings.ollama_model or DEFAULT_LOCAL_MODEL

    def _provider(self, model: str) -> OllamaProvider:
        return OllamaProvider(self._settings.ollama_url, model, self._transport)
