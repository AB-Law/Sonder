"""The endpoint that captures a thought into the Inbox."""

from fastapi import APIRouter, status

from sonder.api.session import Owner
from sonder.notes.service import Inbox, NewNote, Version


def inbox_router(inbox: Inbox) -> APIRouter:
    router = APIRouter(prefix="/inbox", tags=["inbox"])

    @router.post(
        "",
        status_code=status.HTTP_201_CREATED,
        responses={status.HTTP_409_CONFLICT: {}},
    )
    async def capture(new: NewNote, owner: Owner) -> Version:
        return await inbox.capture(owner, new)

    return router
