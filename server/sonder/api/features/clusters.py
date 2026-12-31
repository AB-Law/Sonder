"""The graph of everything: your notes in groups, and one group opened."""

from typing import Annotated

from fastapi import APIRouter, FastAPI, HTTPException, Query, status
from pydantic import Field

from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.graph.cluster_service import (
    ClusterGraphs,
    ClusterMatch,
    ClusterNotFoundError,
    Clusters,
    GraphFilter,
    GroupId,
    OpenCluster,
)
from sonder.spaces.graph_members_service import GraphMembers


class _Page(GraphFilter):
    after: Annotated[int, Field(ge=0)] = 0


class _Find(GraphFilter):
    name: Annotated[str, Field(min_length=1, max_length=200, pattern=r"^[^\x00]*$")]


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(GraphMembers(database), ClusterGraphs(database)))


def _router(spaces: GraphMembers, graphs: ClusterGraphs) -> APIRouter:
    router = APIRouter(tags=["graph"])

    @router.get("/graph/clusters")
    async def graph_clusters(
        owner: Owner, asked: Annotated[_Page, Query()]
    ) -> Clusters:
        separate = await spaces.separate(owner)
        return await graphs.groups(owner, separate, asked.after, asked)

    # POST, so that the words searched for are not written into access logs.
    @router.post("/graph/clusters/find")
    async def find_in_clusters(owner: Owner, asked: _Find) -> ClusterMatch | None:
        separate = await spaces.separate(owner)
        return await graphs.find(owner, separate, asked.name, asked)

    @router.get("/graph/clusters/{group_id}", responses={status.HTTP_404_NOT_FOUND: {}})
    async def graph_cluster(
        group_id: GroupId, owner: Owner, asked: Annotated[_Page, Query()]
    ) -> OpenCluster:
        separate = await spaces.separate(owner)
        try:
            return await graphs.opened(owner, separate, group_id, asked.after, asked)
        except ClusterNotFoundError:
            raise HTTPException(status.HTTP_404_NOT_FOUND) from None

    return router
