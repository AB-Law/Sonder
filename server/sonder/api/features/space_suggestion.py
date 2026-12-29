"""`GET /notes/{note_id}/space-suggestion`: the likely space, or "not sure"."""

from uuid import UUID

from fastapi import APIRouter, FastAPI, status

from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.extraction.space_suggestion_service import (
    SpaceSuggestion,
    SpaceSuggestions,
)


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(SpaceSuggestions(database)))


def _router(suggestions: SpaceSuggestions) -> APIRouter:
    router = APIRouter(tags=["spaces"])

    @router.get(
        "/notes/{note_id}/space-suggestion",
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def suggest_space(note_id: UUID, owner: Owner) -> SpaceSuggestion:
        return await suggestions.for_note(owner, note_id)

    return router
