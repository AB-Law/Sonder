"""Changing what a space is about."""

from uuid import UUID

from fastapi import APIRouter, FastAPI, status
from pydantic import BaseModel

from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.spaces.about_service import SpaceAbout
from sonder.spaces.schemas import Description, Space


class _About(BaseModel):
    description: Description


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(SpaceAbout(database)))


def _router(spaces: SpaceAbout) -> APIRouter:
    """A missing space is refused by the spaces module's handler, in spaces.py."""
    router = APIRouter(tags=["spaces"])

    @router.put(
        "/spaces/{space_id}/description",
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def describe(space_id: UUID, about: _About, owner: Owner) -> Space:
        return await spaces.describe(owner, space_id, about.description)

    return router
