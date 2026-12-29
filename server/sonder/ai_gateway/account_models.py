"""The gateway to the models one account may use: its own local and cloud ones."""

from contextlib import suppress

import httpx2

from sonder.accounts.service import AccountId
from sonder.ai_gateway.cloud_settings import CloudSettings
from sonder.ai_gateway.gateway import AiGateway
from sonder.ai_gateway.key_vault import KeyVault
from sonder.ai_gateway.local_settings import LocalSettings
from sonder.ai_gateway.ollama_embedder import OllamaEmbedder
from sonder.ai_gateway.providers import Provider
from sonder.ai_gateway.schemas import ModelUnavailableError, Place
from sonder.database.service import Database
from sonder.settings import Settings


class AccountModels:
    """The transport is for tests, which talk to pretend models."""

    def __init__(
        self,
        database: Database,
        settings: Settings,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self._database = database
        self._local = LocalSettings(database, settings, transport)
        vault = KeyVault(settings.secret_file)
        self._cloud = CloudSettings(database, vault, transport)

    async def gateway(self, owner: AccountId) -> AiGateway:
        """A model that cannot be used is left out, so its text waits."""
        providers: dict[Place, Provider] = {}
        # Raised for an address or a model that is not on your own computer.
        with suppress(ModelUnavailableError):
            providers[Place.LOCAL] = await self._local.local_model(owner)
        if cloud := await self._cloud.cloud_model(owner):
            providers[Place.CLOUD] = cloud
        embedder: OllamaEmbedder | None = None
        with suppress(ModelUnavailableError):
            embedder = self._local.embedder()
        return AiGateway(self._database, providers, embedder)
