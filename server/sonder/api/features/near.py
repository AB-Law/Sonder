"""The graph around one note: the notes within two links of it."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, FastAPI, Query, status

from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.graph.near_service import NearGraph, NearNotes


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(NearNotes(database)))


def _router(near: NearNotes) -> APIRouter:
    """A missing note is refused by the graph module's handler, in links.py."""
    router = APIRouter(tags=["graph"])

    @router.get("/notes/{note_id}/near", responses={status.HTTP_404_NOT_FOUND: {}})
    async def near_note(
        note_id: UUID, owner: Owner, after: Annotated[int, Query(ge=0)] = 0
    ) -> NearGraph:
        return await near.of_note(owner, note_id, after)

    return router
