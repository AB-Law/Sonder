"""Endpoints to link the signed-in person's notes and list the links."""

from uuid import UUID

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from sonder.api.session import Owner
from sonder.graph.service import (
    Backlink,
    Link,
    LinkAcrossWorldsError,
    LinkedNoteNotFoundError,
    LinkError,
    LinkIdReusedError,
    LinkKind,
    LinkNotFoundError,
    Links,
    NewLink,
    OutgoingLink,
    UnknownParagraphError,
)

# The status and words for each refusal. None repeats what was sent.
_REFUSALS: dict[type[LinkError], tuple[int, str]] = {
    LinkNotFoundError: (status.HTTP_404_NOT_FOUND, "There is no such link."),
    LinkedNoteNotFoundError: (status.HTTP_404_NOT_FOUND, "There is no such note."),
    LinkAcrossWorldsError: (
        status.HTTP_409_CONFLICT,
        'These notes are in different worlds. Only a "based on" link joins them.',
    ),
    LinkIdReusedError: (
        status.HTTP_409_CONFLICT,
        "A different link already has this ID.",
    ),
    UnknownParagraphError: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "The note has no such paragraph.",
    ),
}


class Naming(BaseModel):
    model_config = ConfigDict(frozen=True)

    kind: LinkKind


async def link_refused(_request: Request, error: Exception) -> JSONResponse:
    """Turns what the graph module raises into a reply."""
    for refusal, (code, words) in _REFUSALS.items():
        if isinstance(error, refusal):
            return JSONResponse({"detail": words}, status_code=code)
    raise error


def links_router(links: Links) -> APIRouter:
    router = APIRouter(tags=["links"])
    _add_write_routes(router, links)
    _add_read_routes(router, links)
    return router


def _add_write_routes(router: APIRouter, links: Links) -> None:
    @router.post(
        "/links",
        status_code=status.HTTP_201_CREATED,
        responses={status.HTTP_404_NOT_FOUND: {}, status.HTTP_409_CONFLICT: {}},
    )
    async def create(new: NewLink, owner: Owner) -> Link:
        return await links.create(owner, new)

    @router.patch(
        "/links/{link_id}",
        responses={status.HTTP_404_NOT_FOUND: {}, status.HTTP_409_CONFLICT: {}},
    )
    async def rename(link_id: UUID, naming: Naming, owner: Owner) -> Link:
        return await links.rename(owner, link_id, naming.kind)

    @router.delete(
        "/links/{link_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def remove(link_id: UUID, owner: Owner) -> None:
        await links.remove(owner, link_id)


def _add_read_routes(router: APIRouter, links: Links) -> None:
    @router.get("/notes/{note_id}/links", responses={status.HTTP_404_NOT_FOUND: {}})
    async def outgoing(note_id: UUID, owner: Owner) -> tuple[OutgoingLink, ...]:
        return await links.outgoing(owner, note_id)

    @router.get("/notes/{note_id}/backlinks", responses={status.HTTP_404_NOT_FOUND: {}})
    async def backlinks(
        note_id: UUID, owner: Owner, related: bool = False
    ) -> tuple[Backlink, ...]:
        return await links.backlinks(owner, note_id, related=related)
