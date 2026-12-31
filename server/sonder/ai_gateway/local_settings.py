"""The model server an account chose, and whether it can be used now."""

from contextlib import suppress

import httpx2
from pydantic import BaseModel, HttpUrl, SecretStr, ValidationError

from sonder.accounts.service import AccountId
from sonder.ai_gateway import server_repository, setting_repository
from sonder.ai_gateway.fixed_server import FixedServerError
from sonder.ai_gateway.key_vault import KeyVault
from sonder.ai_gateway.local_models import DEFAULT_LOCAL_MODEL
from sonder.ai_gateway.ollama import OllamaProvider
from sonder.ai_gateway.ollama_embedder import OllamaEmbedder
from sonder.ai_gateway.own_server import OwnServer
from sonder.ai_gateway.providers import Embedder, Prompt, Provider
from sonder.ai_gateway.schemas import (
    BadAddressError,
    KeyCheckResult,
    KeyRejectedError,
    KeyUnreadableError,
    LocalState,
    LocalStatus,
    ModelUnavailableError,
    ServerAddress,
    ServerChoice,
)
from sonder.ai_gateway.server_address import plain, reached, read_address
from sonder.ai_gateway.servers import Server
from sonder.database.service import Database
from sonder.settings import Settings

SHOWN_CHARACTERS = 4


class _Works(BaseModel):
    works: bool


class LocalSettings:
    """The transport is for tests, which talk to a pretend server."""

    def __init__(
        self,
        database: Database,
        settings: Settings,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self._database = database
        self._settings = settings
        self._vault = KeyVault(settings.secret_file)
        self._transport = transport

    async def status(self, owner: AccountId) -> LocalStatus:
        if self._settings.hosted:
            return await self._hosted_status(owner)
        saved = await self._saved(owner)
        server = saved or await self._default(owner)
        state, is_ollama, search_model = await self._look(server, saved is not None)
        return LocalStatus(
            **server.model_dump(exclude={"locked_key"}),
            state=state,
            is_ollama=is_ollama,
            search_model=search_model,
        )

    async def _hosted_status(self, owner: AccountId) -> LocalStatus:
        """No model reads notes there. Where search's one is, is not told."""
        server = await self._default(owner)
        return LocalStatus(
            **server.model_dump(exclude={"address", "locked_key"}),
            address="",
            state=LocalState.OFF,
            can_choose=False,
        )

    async def _look(self, server: Server, saved: bool) -> tuple[LocalState, bool, str]:
        """The state, whether it is Ollama, and its model for search."""
        try:
            own = self._own(server)
        except BadAddressError:
            return LocalState.NOT_LOCAL, False, ""
        # Only an address typed in the app may be outside. The computer's may not.
        if own.outside and not saved:
            return LocalState.NOT_LOCAL, False, ""
        state, is_ollama = await own.state()
        search_model = ""
        if not own.outside:
            with suppress(ModelUnavailableError, KeyRejectedError):
                search_model = await own.search_model()
        return state, is_ollama, search_model

    async def choose(self, owner: AccountId, choice: ServerChoice) -> LocalStatus:
        """Raises BadAddressError, or FixedServerError on a hosted server."""
        self._check_can_choose()
        server = self._as_server(choice, await self._current(owner))
        async with self._database.transaction() as session:
            await server_repository.save(session, owner, server)
        return await self.status(owner)

    async def models(self, owner: AccountId, at: ServerAddress) -> tuple[str, ...]:
        """What the server at an address has. Raises a GatewayError."""
        self._check_can_choose()
        chosen = await self._current(owner)
        choice = ServerChoice(
            **at.model_dump(), message_type=chosen.message_type, model=chosen.model
        )
        return await self._own(self._as_server(choice, chosen)).models()

    async def test(self, owner: AccountId, choice: ServerChoice) -> KeyCheckResult:
        """Asks the model a fixed question. No note text is sent."""
        self._check_can_choose()
        own = self._own(self._as_server(choice, await self._current(owner)))
        prompt = Prompt(task="test_server", texts=("Say it works.",), shape=_Works)
        try:
            provider = await own.any_provider()
            reply = await provider.complete(prompt)
            _Works.model_validate_json(reply.answer)
        except KeyRejectedError:
            return KeyCheckResult.REJECTED
        except ModelUnavailableError:
            return KeyCheckResult.UNREACHABLE
        except (httpx2.HTTPError, ValidationError):
            return KeyCheckResult.FAILED
        return KeyCheckResult.WORKS

    async def model_name(self, owner: AccountId) -> str:
        """The chosen model's name. No server is asked."""
        return (await self._current(owner)).model

    async def local_model(self, owner: AccountId) -> Provider:
        """The model for private text. Raises ModelUnavailableError."""
        # A hosted server's Ollama is for search by meaning only.
        if self._settings.hosted:
            raise ModelUnavailableError
        if saved := await self._saved(owner):
            return await self._own(saved).local_provider()
        # With nothing chosen, it is the Ollama that the computer's settings name.
        default = await self._default(owner)
        return OllamaProvider(self._default_url(), default.model, self._transport)

    async def outside_model(self, owner: AccountId) -> Provider | None:
        """The chosen model when it is outside, so counts as cloud."""
        saved = await self._saved(owner)
        return None if saved is None else self._own(saved).outside_provider()

    async def embedder(self, owner: AccountId) -> Embedder:
        """The chosen server's, else the Ollama that the settings name."""
        found = None
        if saved := await self._saved(owner):
            with suppress(ModelUnavailableError, KeyRejectedError):
                found = await self._own(saved).embedder()
        return found or OllamaEmbedder(self._default_url(), self._transport)

    def _check_can_choose(self) -> None:
        # The server would call whatever address was typed, inside its network.
        if self._settings.hosted:
            raise FixedServerError

    async def _saved(self, owner: AccountId) -> Server | None:
        # One chosen before the server was hosted is not used.
        if self._settings.hosted:
            return None
        async with self._database.transaction() as session:
            return await server_repository.saved(session, owner)

    async def _current(self, owner: AccountId) -> Server:
        return await self._saved(owner) or await self._default(owner)

    async def _default(self, owner: AccountId) -> Server:
        """What the computer's settings name, or the model chosen before."""
        async with self._database.transaction() as session:
            model = await setting_repository.local_model(session, owner)
        return Server(
            address=plain(self._settings.ollama_url),
            model=model or self._settings.ollama_model or DEFAULT_LOCAL_MODEL,
        )

    def _default_url(self) -> HttpUrl:
        return reached(self._settings.ollama_url, self._settings.host_alias)

    def _as_server(self, choice: ServerChoice, before: Server) -> Server:
        address = plain(read_address(choice.address))
        # A key is never sent to an address it was not typed for.
        same = address == before.address
        locked = before.locked_key if same else None
        last_four = before.key_last_four if same else ""
        if choice.key is not None:
            text = choice.key.get_secret_value().strip()
            locked = self._vault.lock(SecretStr(text)) if text else None
            last_four = text[-SHOWN_CHARACTERS:]
        return Server(
            **choice.model_dump(exclude={"address", "key"}),
            address=address,
            locked_key=locked,
            key_last_four=last_four,
        )

    def _own(self, server: Server) -> OwnServer:
        key = None
        if server.locked_key is not None:
            with suppress(KeyUnreadableError):
                key = self._vault.unlock(server.locked_key)
        alias = self._settings.host_alias
        return OwnServer(server, key, alias, self._transport)
