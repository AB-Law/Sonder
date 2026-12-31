"""The graph around one note: the notes within two links of it."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, FastAPI, Query, status
from pydantic import Field

from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.graph.near_service import GraphFilter, NearGraph, NearMatch, NearNotes


class _Page(GraphFilter):
    after: Annotated[int, Field(ge=0)] = 0


class _Find(GraphFilter):
    name: Annotated[str, Field(min_length=1, max_length=200, pattern=r"^[^\x00]*$")]


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(NearNotes(database)))


def _router(near: NearNotes) -> APIRouter:
    """A missing note is refused by the graph module's handler, in links.py."""
    router = APIRouter(tags=["graph"])

    @router.get("/notes/{note_id}/near", responses={status.HTTP_404_NOT_FOUND: {}})
    async def near_note(
        note_id: UUID, owner: Owner, asked: Annotated[_Page, Query()]
    ) -> NearGraph:
        return await near.of_note(owner, note_id, asked.after, asked)

    # POST, so that the words searched for are not written into access logs.
    @router.post(
        "/notes/{note_id}/near/find", responses={status.HTTP_404_NOT_FOUND: {}}
    )
    async def find_near(note_id: UUID, owner: Owner, asked: _Find) -> NearMatch | None:
        return await near.find(owner, note_id, asked.name, asked)

    return router
