"""The views on one topic, "Not my view" and its undo."""

from uuid import UUID

from fastapi import APIRouter, FastAPI, HTTPException, status

from sonder.accounts.service import AccountId
from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.graph.stated_view_service import StatedViews, ViewNotFoundError
from sonder.graph.topic_view_service import DatedView, TopicViews

_GONE = "There is no such view."


class _Views:
    def __init__(self, database: Database) -> None:
        self.topic = TopicViews(database)
        self._stated = StatedViews(database)

    async def reject(self, owner: AccountId, view_id: UUID) -> None:
        try:
            await self._stated.reject(owner, view_id)
        except ViewNotFoundError:
            raise HTTPException(status.HTTP_404_NOT_FOUND, _GONE) from None

    async def take_back(self, owner: AccountId, view_id: UUID) -> None:
        try:
            await self._stated.take_back(owner, view_id)
        except ViewNotFoundError:
            raise HTTPException(status.HTTP_404_NOT_FOUND, _GONE) from None


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(_Views(database)))


def _router(views: _Views) -> APIRouter:
    router = APIRouter(tags=["views"])

    @router.get("/notes/{note_id}/views")
    async def views_on_note(note_id: UUID, owner: Owner) -> tuple[DatedView, ...]:
        return await views.topic.of_note(owner, note_id)

    @router.post(
        "/views/{view_id}/rejection",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def reject_view(view_id: UUID, owner: Owner) -> None:
        await views.reject(owner, view_id)

    @router.delete(
        "/views/{view_id}/rejection",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def take_back_view(view_id: UUID, owner: Owner) -> None:
        await views.take_back(owner, view_id)

    return router
