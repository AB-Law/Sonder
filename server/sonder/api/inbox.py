"""Endpoints for the Inbox: capturing a thought, listing and sorting."""

from uuid import UUID

from fastapi import APIRouter, status

from sonder.api.session import Owner
from sonder.notes.service import (
    Inbox,
    NewNote,
    Sorting,
    Version,
    WaitingThought,
)
from sonder.spaces.service import Spaces


class SortRequest(Sorting):
    """Sorting, and the space the note joins. Spaces are a layer above notes."""

    space_id: UUID | None = None


def inbox_router(inbox: Inbox, spaces: Spaces) -> APIRouter:
    router = APIRouter(prefix="/inbox", tags=["inbox"])

    @router.post(
        "",
        status_code=status.HTTP_201_CREATED,
        responses={status.HTTP_409_CONFLICT: {}},
    )
    async def capture(new: NewNote, owner: Owner) -> Version:
        return await inbox.capture(owner, new)

    @router.get("")
    async def waiting(owner: Owner) -> list[WaitingThought]:
        return await inbox.waiting(owner)

    @router.post(
        "/{note_id}/sort",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}, status.HTTP_409_CONFLICT: {}},
    )
    async def sort(note_id: UUID, sorting: SortRequest, owner: Owner) -> None:
        space = sorting.space_id
        also = None if space is None else spaces.joining(space)
        await inbox.sort(owner, note_id, sorting, also)

    return router
