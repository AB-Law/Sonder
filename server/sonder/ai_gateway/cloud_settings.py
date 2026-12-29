"""Saves, removes and tests keys, and gives the cloud model an account chose."""

import httpx2
from pydantic import SecretStr

from sonder.accounts.service import AccountId
from sonder.ai_gateway import setting_repository as repository
from sonder.ai_gateway import spending
from sonder.ai_gateway.cloud import CloudProvider
from sonder.ai_gateway.cloud_models import (
    CHOICES,
    DEFAULT_CLOUD_MODELS,
    check_cloud_model,
)
from sonder.ai_gateway.key_vault import KeyVault
from sonder.ai_gateway.prices import PRICES
from sonder.ai_gateway.schemas import (
    AiSettings,
    Company,
    KeyCheckResult,
    KeyUnreadableError,
    ModelChoice,
    NoKeyError,
    SavedKey,
    Spending,
    UnpricedModelError,
)
from sonder.database.service import Database

SHOWN_CHARACTERS = 4


class CloudSettings:
    """The transport is for tests, which talk to a pretend company."""

    def __init__(
        self,
        database: Database,
        vault: KeyVault,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self._database = database
        self._vault = vault
        self._transport = transport

    async def current(self, owner: AccountId) -> AiSettings:
        async with self._database.transaction() as session:
            choice = await repository.choice(session, owner)
            keys = await repository.saved_keys(session, owner)
        return AiSettings(
            company=choice.company,
            model=choice.model or DEFAULT_CLOUD_MODELS[choice.company],
            keys=keys,
            models=CHOICES,
        )

    async def set_cap(self, owner: AccountId, cap_microdollars: int) -> Spending:
        async with self._database.transaction() as session:
            await repository.set_cap(session, owner, cap_microdollars)
        return await self.spending(owner)

    async def choose(self, owner: AccountId, choice: ModelChoice) -> AiSettings:
        """Raises UnknownModelError or UnpricedModelError."""
        check_cloud_model(choice.company, choice.model)
        if choice.model and choice.model not in PRICES:
            raise UnpricedModelError
        async with self._database.transaction() as session:
            await repository.choose(session, owner, choice)
        return await self.current(owner)

    async def spending(self, owner: AccountId) -> Spending:
        current = await self.current(owner)
        return await spending.status(self._database, owner, current.model)

    async def save_key(
        self, owner: AccountId, company: Company, key: SecretStr
    ) -> SavedKey:
        saved = SavedKey(
            company=company, last_four=key.get_secret_value()[-SHOWN_CHARACTERS:]
        )
        locked = self._vault.lock(key)
        async with self._database.transaction() as session:
            await repository.save_key(session, owner, saved, locked)
            await repository.choose_if_first(session, owner, company)
        return saved

    async def remove_key(self, owner: AccountId, company: Company) -> None:
        async with self._database.transaction() as session:
            await repository.remove_key(session, owner, company)

    async def test_key(self, owner: AccountId, company: Company) -> KeyCheckResult:
        """Raises NoKeyError, or KeyUnreadableError if it must be entered again."""
        async with self._database.transaction() as session:
            choice = await repository.choice(session, owner)
        chosen = choice.model if choice.company is company else ""
        provider = await self._provider(owner, company, chosen)
        if provider is None:
            raise NoKeyError
        return await provider.check_key()

    async def cloud_model(self, owner: AccountId) -> CloudProvider | None:
        """The chosen company's model, or None without a usable key for it.

        The other company is never used instead.
        """
        async with self._database.transaction() as session:
            choice = await repository.choice(session, owner)
        try:
            return await self._provider(owner, choice.company, choice.model)
        except KeyUnreadableError:
            return None

    async def _provider(
        self, owner: AccountId, company: Company, model: str
    ) -> CloudProvider | None:
        async with self._database.transaction() as session:
            locked = await repository.locked_key(session, owner, company)
        if locked is None:
            return None
        return CloudProvider(
            company,
            model or DEFAULT_CLOUD_MODELS[company],
            self._vault.unlock(locked),
            self._transport,
        )
