"""Adds the routes that the notes module answers, and deleting a note."""

from fastapi import Depends, FastAPI

from sonder.api.conflicts import conflicts_router
from sonder.api.daily_pages import daily_pages_router
from sonder.api.deletion import deletion_router
from sonder.api.groups import groups_router
from sonder.api.inbox import inbox_router
from sonder.api.limits import require_room
from sonder.api.note_list import note_list_router
from sonder.api.note_types import note_types_router
from sonder.api.notes import note_refused, notes_router
from sonder.api.privacy import privacy_router
from sonder.database.service import Database
from sonder.graph.service import linked_outside
from sonder.library.service import NoteDeletion
from sonder.library.storage_service import Storage
from sonder.notes.service import (
    Conflicts,
    DailyPages,
    GroupKind,
    Inbox,
    NoteChoices,
    NoteError,
    NoteGroups,
    NoteList,
    NotePrivacy,
    Notes,
    NoteTypes,
)
from sonder.spaces.service import Spaces


def add_writing_routes(app: FastAPI, database: Database, storage: Storage) -> None:
    # For the routes that keep what a person writes.
    room = [Depends(require_room(storage))]
    app.add_exception_handler(NoteError, note_refused)
    app.include_router(notes_router(Notes(database)), dependencies=room)
    app.include_router(conflicts_router(Conflicts(database)), dependencies=room)
    app.include_router(deletion_router(NoteDeletion(database)))
    app.include_router(privacy_router(NotePrivacy(database)))
    app.include_router(note_list_router(NoteList(database), NoteChoices(database)))
    app.include_router(note_types_router(NoteTypes(database)))
    app.include_router(daily_pages_router(DailyPages(database)))
    app.include_router(groups_router(NoteGroups(database, GroupKind.TAG), "tags"))
    collections = NoteGroups(database, GroupKind.COLLECTION)
    app.include_router(groups_router(collections, "collections"))
    spaces = Spaces(database, linked_outside)
    app.include_router(inbox_router(Inbox(database), spaces), dependencies=room)
