"""The endpoint to delete one of the signed-in person's notes for good."""

from uuid import UUID

from fastapi import APIRouter, status

from sonder.api.session import Owner
from sonder.library.service import NoteDeletion


def deletion_router(deletion: NoteDeletion) -> APIRouter:
    router = APIRouter(prefix="/notes", tags=["notes"])

    @router.delete(
        "/{note_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def remove(note_id: UUID, owner: Owner) -> None:
        await deletion.delete(owner, note_id)

    return router
