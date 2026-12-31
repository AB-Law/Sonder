"""What AI found with no note, for the notes a graph has drawn."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, FastAPI
from pydantic import BaseModel, Field

from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.graph.finds_service import MOST_DOTS, Finds, GraphFinds


class _Drawn(BaseModel):
    # The middle note first, if the graph has one.
    note_ids: Annotated[list[UUID], Field(min_length=1, max_length=MOST_DOTS)]
    # Dots that are not notes, such as closed groups.
    other_dots: Annotated[int, Field(ge=0, le=MOST_DOTS)] = 0


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(GraphFinds(database)))


def _router(finds: GraphFinds) -> APIRouter:
    router = APIRouter(tags=["graph"])

    # POST, because 500 IDs do not fit in an address. Nothing is stored.
    @router.post("/graph/finds")
    async def graph_finds(owner: Owner, drawn: _Drawn) -> Finds:
        return await finds.of_notes(owner, drawn.note_ids, drawn.other_dots)

    return router
