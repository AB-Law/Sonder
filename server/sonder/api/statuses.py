"""Endpoints for the status of notes in spaces."""

from uuid import UUID

from fastapi import APIRouter, status

from sonder.api.session import Owner
from sonder.spaces.service import LabelledStatus, StatusChange, Statuses


def statuses_router(statuses: Statuses) -> APIRouter:
    router = APIRouter(tags=["spaces"])

    @router.get("/notes/{note_id}/statuses", responses={status.HTTP_404_NOT_FOUND: {}})
    async def statuses_of_note(note_id: UUID, owner: Owner) -> list[LabelledStatus]:
        return await statuses.of_note(owner, note_id)

    @router.put(
        "/spaces/{space_id}/notes/{note_id}/status",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_409_CONFLICT: {}},
    )
    async def set_status(
        space_id: UUID, note_id: UUID, change: StatusChange, owner: Owner
    ) -> None:
        await statuses.set(owner, space_id, note_id, change)

    return router
