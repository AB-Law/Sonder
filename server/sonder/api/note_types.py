"""Endpoints for note types, their fields and a note's properties."""

from collections.abc import Generator
from contextlib import contextmanager
from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from sonder.api.session import Owner
from sonder.notes.service import (
    FieldDefinition,
    FieldExistsError,
    InvalidValueError,
    NewNoteType,
    NoteNotFoundError,
    NoteProperties,
    NoteType,
    NoteTypeExistsError,
    NoteTypeNotFoundError,
    NoteTypes,
    TypeChoice,
    UnknownFieldError,
    ValueChanges,
)

NOT_FOUND = status.HTTP_404_NOT_FOUND
CONFLICT = status.HTTP_409_CONFLICT
UNFIT = status.HTTP_422_UNPROCESSABLE_CONTENT

_REPLIES: dict[type[Exception], tuple[int, str]] = {
    NoteNotFoundError: (NOT_FOUND, "There is no such note."),
    NoteTypeNotFoundError: (NOT_FOUND, "There is no such type."),
    NoteTypeExistsError: (CONFLICT, "A type with this name or ID already exists."),
    FieldExistsError: (CONFLICT, "A field with this name or ID already exists."),
    UnknownFieldError: (UNFIT, "The note's type has no such field."),
    InvalidValueError: (UNFIT, "A value does not suit its field."),
}


@contextmanager
def _refusals() -> Generator[None]:
    """Turn a refusal into a reply that repeats nothing that was sent."""
    try:
        yield
    except tuple(_REPLIES) as error:
        raise HTTPException(*_REPLIES[type(error)]) from None


def note_types_router(types: NoteTypes) -> APIRouter:
    router = APIRouter(tags=["note_types"])
    _add_type_routes(router, types)
    _add_property_routes(router, types)
    return router


def _add_type_routes(router: APIRouter, types: NoteTypes) -> None:
    @router.get("/note-types")
    async def all_types(owner: Owner) -> list[NoteType]:
        return await types.all(owner)

    @router.post(
        "/note-types",
        status_code=status.HTTP_201_CREATED,
        responses={CONFLICT: {}},
    )
    async def create(new: NewNoteType, owner: Owner) -> NoteType:
        with _refusals():
            return await types.create(owner, new)

    @router.post(
        "/note-types/{type_id}/fields",
        status_code=status.HTTP_201_CREATED,
        responses={NOT_FOUND: {}, CONFLICT: {}},
    )
    async def add_field(
        type_id: UUID, field: FieldDefinition, owner: Owner
    ) -> NoteType:
        with _refusals():
            return await types.add_field(owner, type_id, field)


def _add_property_routes(router: APIRouter, types: NoteTypes) -> None:
    @router.get("/notes/{note_id}/properties", responses={NOT_FOUND: {}})
    async def properties(note_id: UUID, owner: Owner) -> NoteProperties:
        with _refusals():
            return await types.properties(owner, note_id)

    @router.put("/notes/{note_id}/type", responses={NOT_FOUND: {}})
    async def set_type(
        note_id: UUID, choice: TypeChoice, owner: Owner
    ) -> NoteProperties:
        with _refusals():
            return await types.set_type(owner, note_id, choice.type_id)

    @router.patch("/notes/{note_id}/properties", responses={NOT_FOUND: {}})
    async def set_values(
        note_id: UUID, changes: ValueChanges, owner: Owner
    ) -> NoteProperties:
        with _refusals():
            return await types.set_values(owner, note_id, changes)
