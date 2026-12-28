"""Builds the FastAPI application."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute

from sonder.accounts.service import Accounts
from sonder.api.accounts import accounts_router
from sonder.api.conflicts import conflicts_router
from sonder.api.daily_pages import daily_pages_router
from sonder.api.deletion import deletion_router
from sonder.api.errors import invalid_request
from sonder.api.export import export_router
from sonder.api.groups import groups_router
from sonder.api.health import health_router
from sonder.api.images import image_refused, images_router
from sonder.api.inbox import inbox_router
from sonder.api.links import link_refused, links_router
from sonder.api.maps import maps_router
from sonder.api.note_list import note_list_router
from sonder.api.note_types import note_types_router
from sonder.api.notes import note_refused, notes_router
from sonder.api.preferences import preferences_router
from sonder.api.privacy import privacy_router
from sonder.api.search import search_router
from sonder.api.session import SessionCookie, require_sign_in
from sonder.api.spaces import space_refused, spaces_router
from sonder.database.service import Database
from sonder.graph.service import LinkError, Links, NoteMaps, linked_outside
from sonder.library.service import Exports, ImageError, Images, NoteDeletion
from sonder.notes.service import (
    Conflicts,
    DailyPages,
    GroupKind,
    Inbox,
    NoteError,
    NoteGroups,
    NoteList,
    NotePrivacy,
    Notes,
    NoteTypes,
)
from sonder.search.service import Search
from sonder.settings import Settings
from sonder.spaces.service import SpaceError, Spaces


def operation_id(route: APIRoute) -> str:
    """Names the client's function for a route: the tag, then the handler."""
    return "_".join([*(str(tag) for tag in route.tags[:1]), route.name])


def _add_refusals(app: FastAPI) -> None:
    """The reply to each kind of refusal."""
    app.add_exception_handler(RequestValidationError, invalid_request)
    app.add_exception_handler(NoteError, note_refused)
    app.add_exception_handler(LinkError, link_refused)
    app.add_exception_handler(ImageError, image_refused)
    app.add_exception_handler(SpaceError, space_refused)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    database = Database(settings.database_url)
    accounts = Accounts(database)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
        yield
        await database.close()

    app = FastAPI(
        title="Sonder",
        lifespan=lifespan,
        generate_unique_id_function=operation_id,
        dependencies=[Depends(require_sign_in(accounts))],
    )
    _add_refusals(app)
    app.include_router(health_router(database))
    cookie = SessionCookie(secure=settings.secure_cookie)
    app.include_router(accounts_router(accounts, cookie))
    app.include_router(preferences_router(accounts))
    _add_note_routes(app, database)
    app.include_router(links_router(Links(database)))
    app.include_router(maps_router(NoteMaps(database)))
    app.include_router(search_router(Search(database)))
    app.include_router(spaces_router(Spaces(database, linked_outside)))
    app.include_router(images_router(Images(database, settings.files_dir)))
    app.include_router(export_router(Exports(database, settings.files_dir)))
    return app


def _add_note_routes(app: FastAPI, database: Database) -> None:
    """The routes that the notes module answers, and deleting a note."""
    app.include_router(notes_router(Notes(database)))
    app.include_router(conflicts_router(Conflicts(database)))
    app.include_router(deletion_router(NoteDeletion(database)))
    app.include_router(privacy_router(NotePrivacy(database)))
    app.include_router(note_list_router(NoteList(database)))
    app.include_router(note_types_router(NoteTypes(database)))
    app.include_router(daily_pages_router(DailyPages(database)))
    app.include_router(groups_router(NoteGroups(database, GroupKind.TAG), "tags"))
    collections = NoteGroups(database, GroupKind.COLLECTION)
    app.include_router(groups_router(collections, "collections"))
    app.include_router(inbox_router(Inbox(database)))
