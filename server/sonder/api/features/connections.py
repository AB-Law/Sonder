"""The connections of the "Me" page: list them, and keep or reject one."""

from uuid import UUID

from fastapi import APIRouter, FastAPI, HTTPException, status

from sonder.accounts.service import AccountId
from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.extraction.connection_state_service import ConnectionStates
from sonder.graph.connection_service import (
    Connection,
    ConnectionChoice,
    ConnectionNotFoundError,
    Connections,
)
from sonder.graph.schemas import Frozen


class MeConnections(Frozen):
    """Newest first, with whether AI is still looking."""

    waiting: bool
    failed: bool
    connections: tuple[Connection, ...]


class Chosen(Frozen):
    state: ConnectionChoice


class _Me:
    def __init__(self, database: Database) -> None:
        self._connections = Connections(database)
        self._states = ConnectionStates(database)

    async def listed(self, owner: AccountId) -> MeConnections:
        jobs = await self._states.of(owner)
        return MeConnections(
            waiting=jobs.waiting,
            failed=jobs.failed,
            connections=await self._connections.listed(owner),
        )

    async def choose(
        self, owner: AccountId, connection_id: UUID, to: ConnectionChoice
    ) -> None:
        try:
            await self._connections.choose(owner, connection_id, to)
        except ConnectionNotFoundError:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND, "There is no such connection."
            ) from None


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(_Me(database)))


def _router(me: _Me) -> APIRouter:
    router = APIRouter(prefix="/connections", tags=["connections"])

    @router.get("")
    async def list_connections(owner: Owner) -> MeConnections:
        return await me.listed(owner)

    @router.put(
        "/{connection_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def choose_connection(
        connection_id: UUID, chosen: Chosen, owner: Owner
    ) -> None:
        await me.choose(owner, connection_id, chosen.state)

    return router
