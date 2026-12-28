"""Endpoints to remember and read where the boxes on a note's map are."""

from uuid import UUID

from fastapi import APIRouter, status

from sonder.api.session import Owner
from sonder.graph.service import BoxPosition, NoteMaps, Place


def maps_router(maps: NoteMaps) -> APIRouter:
    """A missing note is refused by the graph module's handler, in links.py."""
    router = APIRouter(tags=["maps"])

    @router.get("/notes/{note_id}/map", responses={status.HTTP_404_NOT_FOUND: {}})
    async def positions(note_id: UUID, owner: Owner) -> tuple[BoxPosition, ...]:
        return await maps.positions(owner, note_id)

    @router.put(
        "/notes/{note_id}/map/{box_note_id}",
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def place(
        note_id: UUID, box_note_id: UUID, at: Place, owner: Owner
    ) -> BoxPosition:
        box = BoxPosition(note_id=box_note_id, x=at.x, y=at.y)
        return await maps.place(owner, note_id, box)

    return router
