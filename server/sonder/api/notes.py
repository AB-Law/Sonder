"""Endpoints to create, save and read the signed-in person's notes."""

from uuid import UUID

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from sonder.api.session import Owner
from sonder.notes.service import (
    Change,
    ConflictChangedError,
    Content,
    FieldExistsError,
    GroupExistsError,
    GroupNotFoundError,
    InvalidContentError,
    InvalidCursorError,
    InvalidValueError,
    NewNote,
    Note,
    NoteError,
    NoteExistsError,
    NoteNotFoundError,
    Notes,
    NoteTypeExistsError,
    NoteTypeNotFoundError,
    NoTimeZoneError,
    NotInInboxError,
    Restore,
    Saved,
    UnknownBaseError,
    UnknownFieldError,
    UnstorableTextError,
    Version,
    VersionIdReusedError,
    VersionSummary,
)

# The status and words for each refusal. None repeats what was sent.
_REFUSALS: dict[type[NoteError], tuple[int, str]] = {
    NoteNotFoundError: (status.HTTP_404_NOT_FOUND, "There is no such note."),
    NoteExistsError: (
        status.HTTP_409_CONFLICT,
        "A different note already has this ID.",
    ),
    VersionIdReusedError: (
        status.HTTP_409_CONFLICT,
        "This version ID was already used for a different change.",
    ),
    UnknownBaseError: (
        status.HTTP_409_CONFLICT,
        "This note does not have the version the change started from.",
    ),
    ConflictChangedError: (
        status.HTTP_409_CONFLICT,
        "This note has changed since the two versions were opened.",
    ),
    # Before InvalidContentError, which it is a kind of.
    UnstorableTextError: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "This text has a hidden character that cannot be saved.",
    ),
    InvalidContentError: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "This is not a document with a separate ID for every paragraph.",
    ),
    InvalidCursorError: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "This is not the place a page of this list ended.",
    ),
    NoTimeZoneError: (status.HTTP_409_CONFLICT, "Save a time zone first."),
    NotInInboxError: (
        status.HTTP_404_NOT_FOUND,
        "This is not waiting in the Inbox.",
    ),
    NoteTypeNotFoundError: (status.HTTP_404_NOT_FOUND, "There is no such type."),
    NoteTypeExistsError: (
        status.HTTP_409_CONFLICT,
        "A type with this name or ID already exists.",
    ),
    FieldExistsError: (
        status.HTTP_409_CONFLICT,
        "A field with this name or ID already exists.",
    ),
    GroupNotFoundError: (
        status.HTTP_404_NOT_FOUND,
        "There is no such tag or collection.",
    ),
    GroupExistsError: (
        status.HTTP_409_CONFLICT,
        "This name or ID is already in use.",
    ),
    UnknownFieldError: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "The note's type has no such field.",
    ),
    InvalidValueError: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "A value does not suit its field.",
    ),
}


class Edit(BaseModel):
    """A new text for a note, and the version it was edited from."""

    model_config = ConfigDict(frozen=True)

    version_id: UUID
    based_on_id: UUID
    content: Content


class Restoring(BaseModel):
    """The ID of the new version, and the version that is the latest now."""

    model_config = ConfigDict(frozen=True)

    version_id: UUID
    based_on_id: UUID


async def note_refused(_request: Request, error: Exception) -> JSONResponse:
    """Turns what the notes module raises into a reply."""
    for refusal, (code, words) in _REFUSALS.items():
        if isinstance(error, refusal):
            return JSONResponse({"detail": words}, status_code=code)
    raise error


def notes_router(notes: Notes) -> APIRouter:
    router = APIRouter(prefix="/notes", tags=["notes"])
    _add_write_routes(router, notes)
    _add_read_routes(router, notes)
    _add_history_routes(router, notes)
    return router


def _add_write_routes(router: APIRouter, notes: Notes) -> None:
    @router.post(
        "",
        status_code=status.HTTP_201_CREATED,
        responses={status.HTTP_409_CONFLICT: {}},
    )
    async def create(new: NewNote, owner: Owner) -> Version:
        return await notes.create(owner, new)

    @router.post(
        "/{note_id}/versions",
        responses={status.HTTP_404_NOT_FOUND: {}, status.HTTP_409_CONFLICT: {}},
    )
    async def save(note_id: UUID, edit: Edit, owner: Owner) -> Saved:
        change = Change(
            note_id=note_id,
            version_id=edit.version_id,
            based_on_id=edit.based_on_id,
            content=edit.content,
        )
        return await notes.save(owner, change)


def _add_read_routes(router: APIRouter, notes: Notes) -> None:
    @router.get("/{note_id}", responses={status.HTTP_404_NOT_FOUND: {}})
    async def read(note_id: UUID, owner: Owner) -> Note:
        return await notes.latest(owner, note_id)

    @router.get(
        "/{note_id}/versions/{version_id}",
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def read_version(note_id: UUID, version_id: UUID, owner: Owner) -> Version:
        return await notes.version(owner, note_id, version_id)


def _add_history_routes(router: APIRouter, notes: Notes) -> None:
    @router.get("/{note_id}/versions", responses={status.HTTP_404_NOT_FOUND: {}})
    async def history(note_id: UUID, owner: Owner) -> tuple[VersionSummary, ...]:
        return await notes.history(owner, note_id)

    @router.post(
        "/{note_id}/versions/{version_id}/restore",
        responses={status.HTTP_404_NOT_FOUND: {}, status.HTTP_409_CONFLICT: {}},
    )
    async def restore(
        note_id: UUID, version_id: UUID, restoring: Restoring, owner: Owner
    ) -> Saved:
        wanted = Restore(
            note_id=note_id,
            from_id=version_id,
            version_id=restoring.version_id,
            based_on_id=restoring.based_on_id,
        )
        return await notes.restore(owner, wanted)
