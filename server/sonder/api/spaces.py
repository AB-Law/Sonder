"""Endpoints for spaces and the notes in them."""

from uuid import UUID

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from sonder.api.session import Owner
from sonder.spaces.service import (
    Arrangement,
    CircularOrderError,
    EventNotFoundError,
    EventPlacesOthersError,
    NewSpace,
    NoteInAnotherWorldError,
    NoteNotInSpaceError,
    NoteStillLinkedError,
    OverviewBlock,
    Renaming,
    SeparateSpaceHasNotesError,
    SharedNote,
    SharedNotesError,
    Space,
    SpaceError,
    SpaceExistsError,
    SpaceNote,
    SpaceNotFoundError,
    Spaces,
    Split,
    Splitting,
    Switches,
    UnknownBlockTypeError,
)

NOT_FOUND = status.HTTP_404_NOT_FOUND
CONFLICT = status.HTTP_409_CONFLICT
NO_CONTENT = status.HTTP_204_NO_CONTENT

# The status and words for each refusal. None repeats what was sent.
_REFUSALS: dict[type[SpaceError], tuple[int, str]] = {
    SpaceNotFoundError: (NOT_FOUND, "There is no such space."),
    SpaceExistsError: (CONFLICT, "A different space already has this ID."),
    UnknownBlockTypeError: (NOT_FOUND, "There is no such note type."),
    NoteInAnotherWorldError: (CONFLICT, "This note belongs to another world."),
    NoteStillLinkedError: (
        CONFLICT,
        "This note is linked to others in this world. Remove those links first.",
    ),
    SeparateSpaceHasNotesError: (
        CONFLICT,
        "Take the notes out of this separate space before removing it.",
    ),
    EventNotFoundError: (NOT_FOUND, "There is no such event."),
    CircularOrderError: (
        CONFLICT,
        "That makes a circle: the other event is already placed by way of this one.",
    ),
    EventPlacesOthersError: (CONFLICT, "Move the events placed by this one first."),
    NoteNotInSpaceError: (CONFLICT, "Put the note in the space first."),
}


class SharedNotes(BaseModel):
    """Why a space cannot be kept separate yet, or a note cannot go into one."""

    detail: str
    shared: tuple[SharedNote, ...]


async def space_refused(_request: Request, error: Exception) -> JSONResponse:
    if isinstance(error, SharedNotesError):
        body = SharedNotes(detail="Split these notes first.", shared=error.notes)
        return JSONResponse(body.model_dump(mode="json"), status_code=CONFLICT)
    for kind, (code, words) in _REFUSALS.items():
        if isinstance(error, kind):
            return JSONResponse({"detail": words}, status_code=code)
    raise error


def spaces_router(spaces: Spaces, splitting: Splitting) -> APIRouter:
    router = APIRouter(tags=["spaces"])
    _add_space_routes(router, spaces)
    _add_separate_route(router, splitting)
    _add_overview_routes(router, spaces)
    _add_member_routes(router, spaces, "/spaces/{space_id}/notes")

    @router.get("/notes/{note_id}/spaces", responses={NOT_FOUND: {}})
    async def of_note(note_id: UUID, owner: Owner) -> list[Space]:
        return await spaces.of_note(owner, note_id)

    return router


def _add_space_routes(router: APIRouter, spaces: Spaces) -> None:
    @router.get("/spaces")
    async def all_spaces(owner: Owner) -> list[Space]:
        return await spaces.all(owner)

    @router.post(
        "/spaces", status_code=status.HTTP_201_CREATED, responses={CONFLICT: {}}
    )
    async def create(new: NewSpace, owner: Owner) -> Space:
        return await spaces.create(owner, new)

    @router.get("/spaces/{space_id}", responses={NOT_FOUND: {}})
    async def one(space_id: UUID, owner: Owner) -> Space:
        return await spaces.get(owner, space_id)

    @router.put("/spaces/{space_id}/name", responses={NOT_FOUND: {}})
    async def rename(space_id: UUID, renaming: Renaming, owner: Owner) -> Space:
        return await spaces.rename(owner, space_id, renaming)

    @router.put("/spaces/{space_id}/switches", responses={NOT_FOUND: {}})
    async def switch(space_id: UUID, switches: Switches, owner: Owner) -> Space:
        return await spaces.switch(owner, space_id, switches)

    @router.delete(
        "/spaces/{space_id}",
        status_code=NO_CONTENT,
        responses={NOT_FOUND: {}, CONFLICT: {}},
    )
    async def remove(space_id: UUID, owner: Owner) -> None:
        await spaces.remove(owner, space_id)


def _add_separate_route(router: APIRouter, splitting: Splitting) -> None:
    @router.put(
        "/spaces/{space_id}/separate",
        responses={NOT_FOUND: {}, CONFLICT: {"model": SharedNotes}},
    )
    async def keep_separate(
        space_id: UUID, owner: Owner, split: Split | None = None
    ) -> Space:
        return await splitting.split(owner, space_id, split or Split())


def _add_overview_routes(router: APIRouter, spaces: Spaces) -> None:
    @router.get("/spaces/{space_id}/overview", responses={NOT_FOUND: {}})
    async def overview(space_id: UUID, owner: Owner) -> list[OverviewBlock]:
        return await spaces.overview(owner, space_id)

    @router.put("/spaces/{space_id}/blocks", responses={NOT_FOUND: {}})
    async def arrange(space_id: UUID, arrangement: Arrangement, owner: Owner) -> Space:
        return await spaces.arrange(owner, space_id, arrangement)


def _add_member_routes(router: APIRouter, spaces: Spaces, path: str) -> None:
    @router.get(path, responses={NOT_FOUND: {}})
    async def notes(space_id: UUID, owner: Owner) -> list[SpaceNote]:
        return await spaces.notes(owner, space_id)

    @router.put(
        f"{path}/{{note_id}}",
        status_code=NO_CONTENT,
        responses={NOT_FOUND: {}, CONFLICT: {"model": SharedNotes}},
    )
    async def add_note(
        space_id: UUID, note_id: UUID, owner: Owner, *, move: bool = False
    ) -> None:
        await spaces.add_note(owner, space_id, note_id, move=move)

    @router.delete(
        f"{path}/{{note_id}}",
        status_code=NO_CONTENT,
        responses={NOT_FOUND: {}, CONFLICT: {}},
    )
    async def remove_note(space_id: UUID, note_id: UUID, owner: Owner) -> None:
        await spaces.remove_note(owner, space_id, note_id)
