"""Endpoints to choose between two versions of the signed-in person's note."""

from uuid import UUID

from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict

from sonder.api.session import Owner
from sonder.notes.service import Choice, Conflict, Conflicts, Version


class Choosing(BaseModel):
    """The two versions on screen, the one to keep, and an ID for a new one."""

    model_config = ConfigDict(frozen=True)

    latest_id: UUID
    other_id: UUID
    keep_id: UUID
    version_id: UUID


def conflicts_router(conflicts: Conflicts) -> APIRouter:
    router = APIRouter(prefix="/notes", tags=["notes"])

    @router.get("/{note_id}/conflict", responses={status.HTTP_404_NOT_FOUND: {}})
    async def waiting(note_id: UUID, owner: Owner) -> Conflict | None:
        return await conflicts.waiting(owner, note_id)

    @router.post(
        "/{note_id}/conflict",
        responses={status.HTTP_404_NOT_FOUND: {}, status.HTTP_409_CONFLICT: {}},
    )
    async def choose(note_id: UUID, choosing: Choosing, owner: Owner) -> Version:
        choice = Choice(note_id=note_id, **choosing.model_dump())
        return await conflicts.choose(owner, choice)

    return router
