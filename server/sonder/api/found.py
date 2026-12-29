"""Endpoints for what AI found in a note: seeing it, saying no, and undoing that."""

from uuid import UUID

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

from sonder.api.session import Owner
from sonder.extraction.service import NoteState, NoteStates
from sonder.graph.service import (
    Findings,
    FoundList,
    FoundLists,
    PuttingBack,
    RemovedItem,
    RemovedLink,
)
from sonder.notes.service import NotePrivacy, PrivacyLevel


class NoteFound(FoundList):
    """What AI found in a note, and where AI is with it."""

    state: NoteState


async def found_refused(_request: Request, _error: Exception) -> JSONResponse:
    """Removing a link is in links.py. Every refusal here is about a thing gone."""
    return JSONResponse(
        {"detail": "That is no longer there."}, status_code=status.HTTP_404_NOT_FOUND
    )


def found_router(
    states: NoteStates,
    privacy: NotePrivacy,
    lists: FoundLists,
    findings: Findings,
    putting_back: PuttingBack,
) -> APIRouter:
    router = APIRouter(tags=["found"])
    _add_read_route(router, states, privacy, lists)
    _add_answer_routes(router, findings, putting_back)
    return router


def _add_read_route(
    router: APIRouter, states: NoteStates, privacy: NotePrivacy, lists: FoundLists
) -> None:
    @router.get("/notes/{note_id}/found", responses={status.HTTP_404_NOT_FOUND: {}})
    async def read(note_id: UUID, owner: Owner) -> NoteFound:
        level = (await privacy.get(owner, note_id)).level
        state = (
            NoteState.NO_AI
            if level is PrivacyLevel.NO_AI
            else await states.of_note(owner, note_id)
        )
        found = await lists.of_note(owner, note_id)
        return NoteFound(
            state=state,
            links=found.links,
            items=found.items,
            questions=found.questions,
        )


def _add_answer_routes(
    router: APIRouter, findings: Findings, putting_back: PuttingBack
) -> None:
    @router.delete(
        "/found/mentions/{mention_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def reject_item(mention_id: UUID, owner: Owner) -> None:
        await findings.reject_mention(owner, mention_id)

    @router.post(
        "/notes/{note_id}/found/links",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def put_link_back(note_id: UUID, removed: RemovedLink, owner: Owner) -> None:
        await putting_back.link(owner, note_id, removed)

    @router.post(
        "/notes/{note_id}/found/items",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def put_item_back(note_id: UUID, removed: RemovedItem, owner: Owner) -> None:
        await putting_back.item(owner, note_id, removed)
