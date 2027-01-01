"""The gateway to the models one account may use: its own local and cloud ones."""

from contextlib import suppress
from copy import copy

import httpx2

from sonder.accounts.service import AccountId
from sonder.ai_gateway.cloud_settings import CloudSettings
from sonder.ai_gateway.gateway import AiGateway
from sonder.ai_gateway.key_vault import KeyVault
from sonder.ai_gateway.local_settings import LocalSettings
from sonder.ai_gateway.providers import Background, Embedder, Provider
from sonder.ai_gateway.schemas import (
    ModelUnavailableError,
    NoKeyError,
    Place,
)
from sonder.database.service import Database
from sonder.settings import Settings


class AccountModels:
    """The transport is for tests, which talk to pretend models."""

    def __init__(
        self,
        database: Database,
        settings: Settings,
        transport: httpx2.AsyncBaseTransport | None = None,
        background: Background | None = None,
    ) -> None:
        self._database = database
        self._background = background
        self._local = LocalSettings(database, settings, transport)
        vault = KeyVault(settings.secret_file)
        self._cloud = CloudSettings(database, vault, transport)
        self._only: Place | None = None

    @property
    def cloud(self) -> CloudSettings:
        return self._cloud

    @property
    def local(self) -> LocalSettings:
        return self._local

    def choosing(self, place: Place) -> "AccountModels":
        """The same models, kept to one choice. "Local" never calls a company.

        "Cloud" never reads cloud text locally: without a saved key, or room
        under the cap, it refuses instead. Private text still stays local.
        """
        chosen = copy(self)
        chosen._only = place
        return chosen

    async def gateway(self, owner: AccountId) -> AiGateway:
        """A model that cannot be used is left out, so its text waits."""
        providers: dict[Place, Provider] = {}
        # A server that is off, or not known to be yours, is left out.
        with suppress(ModelUnavailableError):
            providers[Place.LOCAL] = await self._local.local_model(owner)
        outside = None
        if self._only is not Place.LOCAL:
            # A chosen server outside your network is used instead of a company.
            outside = await self._local.outside_model(owner)
            if cloud := outside or await self._cloud.cloud_model(owner):
                providers[Place.CLOUD] = cloud
            elif self._only is Place.CLOUD:
                raise NoKeyError
        embedder: Embedder | None = None
        with suppress(ModelUnavailableError):
            embedder = await self._local.embedder(owner)
        return AiGateway(
            self._database,
            providers,
            embedder,
            stays_in_cloud=self._only is Place.CLOUD,
            uncounted_cloud=outside is not None,
            background=self._background,
        )
