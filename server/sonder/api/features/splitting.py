"""`PUT /spaces/{space_id}/separate`: keeps a space separate, copying as chosen."""

from uuid import UUID

from fastapi import APIRouter, FastAPI, status

from sonder.api.session import Owner
from sonder.api.spaces import SharedNotes
from sonder.database.service import Database
from sonder.graph.service import copy_links, linked_outside
from sonder.spaces.service import Space
from sonder.spaces.splitting_service import Split, Splitting


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(Splitting(database, linked_outside, copy_links)))


def _router(splitting: Splitting) -> APIRouter:
    router = APIRouter(tags=["spaces"])

    @router.put(
        "/spaces/{space_id}/separate",
        responses={
            status.HTTP_404_NOT_FOUND: {},
            status.HTTP_409_CONFLICT: {"model": SharedNotes},
        },
    )
    async def keep_separate(
        space_id: UUID, owner: Owner, split: Split | None = None
    ) -> Space:
        return await splitting.split(owner, space_id, split or Split())

    return router
