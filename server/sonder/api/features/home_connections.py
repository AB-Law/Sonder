"""The connections from "Me" on Home. Reading only: they are answered on "Me".

A route of its own, so that the rest of Home never waits to hear whether AI on
this computer is running.
"""

from fastapi import APIRouter, FastAPI

from sonder.api.session import Owner
from sonder.assistant.home_connections_service import (
    HomeConnections,
    TopConnections,
)
from sonder.database.service import Database


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(TopConnections(database)))


def _router(top: TopConnections) -> APIRouter:
    router = APIRouter(prefix="/home/connections", tags=["home"])

    @router.get("")
    async def read_connections(owner: Owner, local_runs: bool) -> HomeConnections:
        return await top.of(owner, local_runs)

    return router
