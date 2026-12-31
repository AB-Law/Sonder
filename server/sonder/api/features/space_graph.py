"""The graph of one space: its notes and the links among them."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, FastAPI, Query, status
from pydantic import Field

from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.graph.space_graph_service import (
    GraphFilter,
    SpaceGraph,
    SpaceGraphs,
    SpaceMatch,
)
from sonder.spaces.graph_members_service import GraphMembers


class _Page(GraphFilter):
    after: Annotated[int, Field(ge=0)] = 0


class _Find(GraphFilter):
    name: Annotated[str, Field(min_length=1, max_length=200, pattern=r"^[^\x00]*$")]


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(GraphMembers(database), SpaceGraphs(database)))


def _router(members: GraphMembers, graphs: SpaceGraphs) -> APIRouter:
    """A missing space is refused by the spaces module's handler, in spaces.py."""
    router = APIRouter(tags=["graph"])

    @router.get("/spaces/{space_id}/graph", responses={status.HTTP_404_NOT_FOUND: {}})
    async def space_graph(
        space_id: UUID, owner: Owner, asked: Annotated[_Page, Query()]
    ) -> SpaceGraph:
        notes = await members.of_space(owner, space_id)
        return await graphs.of_notes(owner, notes, asked.after, asked)

    # POST, so that the words searched for are not written into access logs.
    @router.post(
        "/spaces/{space_id}/graph/find", responses={status.HTTP_404_NOT_FOUND: {}}
    )
    async def find_in_space_graph(
        space_id: UUID, owner: Owner, asked: _Find
    ) -> SpaceMatch | None:
        notes = await members.of_space(owner, space_id)
        return await graphs.find(owner, notes, asked.name, asked)

    return router
