"""Endpoints for the status of notes in spaces."""

from uuid import UUID

from fastapi import APIRouter, status

from sonder.api.session import Owner
from sonder.extraction.contradiction_queue_service import ContradictionChecks
from sonder.spaces.service import LabelledStatus, NoteStatus, StatusChange, Statuses


def statuses_router(statuses: Statuses, checks: ContradictionChecks) -> APIRouter:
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
        if change.status is NoteStatus.CANON:
            await checks.made_canon(owner, note_id)

    return router
