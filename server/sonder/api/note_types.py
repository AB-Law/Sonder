"""Endpoints for note types, their fields and a note's properties."""

from uuid import UUID

from fastapi import APIRouter, status

from sonder.api.session import Owner
from sonder.notes.service import (
    FieldDefinition,
    NewNoteType,
    NoteProperties,
    NoteType,
    NoteTypes,
    TypeChoice,
    TypeRenaming,
    ValueChanges,
)
from sonder.spaces.service import forget_type_blocks

NOT_FOUND = status.HTTP_404_NOT_FOUND
CONFLICT = status.HTTP_409_CONFLICT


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
        return await types.create(owner, new)

    @router.patch("/note-types/{type_id}", responses={NOT_FOUND: {}, CONFLICT: {}})
    async def rename(type_id: UUID, renaming: TypeRenaming, owner: Owner) -> NoteType:
        return await types.rename(owner, type_id, renaming.name)

    @router.delete(
        "/note-types/{type_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={NOT_FOUND: {}},
    )
    async def delete(type_id: UUID, owner: Owner) -> None:
        await types.delete(owner, type_id, forget_type_blocks)

    @router.post(
        "/note-types/{type_id}/fields",
        status_code=status.HTTP_201_CREATED,
        responses={NOT_FOUND: {}, CONFLICT: {}},
    )
    async def add_field(
        type_id: UUID, field: FieldDefinition, owner: Owner
    ) -> NoteType:
        return await types.add_field(owner, type_id, field)


def _add_property_routes(router: APIRouter, types: NoteTypes) -> None:
    @router.get("/notes/{note_id}/properties", responses={NOT_FOUND: {}})
    async def properties(note_id: UUID, owner: Owner) -> NoteProperties:
        return await types.properties(owner, note_id)

    @router.put("/notes/{note_id}/type", responses={NOT_FOUND: {}})
    async def set_type(
        note_id: UUID, choice: TypeChoice, owner: Owner
    ) -> NoteProperties:
        return await types.set_type(owner, note_id, choice.type_id)

    @router.patch("/notes/{note_id}/properties", responses={NOT_FOUND: {}})
    async def set_values(
        note_id: UUID, changes: ValueChanges, owner: Owner
    ) -> NoteProperties:
        return await types.set_values(owner, note_id, changes)
