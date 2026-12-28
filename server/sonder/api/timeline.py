"""Endpoints for the timeline of a space. Refusals are worded in spaces.py."""

from uuid import UUID

from fastapi import APIRouter, status

from sonder.api.session import Owner
from sonder.spaces.service import EventDetails, Timeline, TimelineEvent

NOT_FOUND = status.HTTP_404_NOT_FOUND
CONFLICT = status.HTTP_409_CONFLICT


def timeline_router(timeline: Timeline) -> APIRouter:
    router = APIRouter(prefix="/spaces/{space_id}/timeline", tags=["timeline"])

    @router.get("", responses={NOT_FOUND: {}})
    async def events(space_id: UUID, owner: Owner) -> list[TimelineEvent]:
        return await timeline.events(owner, space_id)

    @router.put("/{event_id}", responses={NOT_FOUND: {}, CONFLICT: {}})
    async def save(
        space_id: UUID, event_id: UUID, details: EventDetails, owner: Owner
    ) -> list[TimelineEvent]:
        await timeline.save(owner, space_id, event_id, details)
        return await timeline.events(owner, space_id)

    @router.delete(
        "/{event_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={NOT_FOUND: {}, CONFLICT: {}},
    )
    async def remove(space_id: UUID, event_id: UUID, owner: Owner) -> None:
        await timeline.remove(owner, space_id, event_id)

    return router
