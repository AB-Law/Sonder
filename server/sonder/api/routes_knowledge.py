"""Adds the routes for links between notes, their maps and search."""

from fastapi import FastAPI

from sonder.ai_gateway.service import AccountModels
from sonder.api.links import link_refused, links_router
from sonder.api.maps import maps_router
from sonder.api.search import search_router
from sonder.database.service import Database
from sonder.graph.service import LinkError, Links, NoteMaps, linked_outside
from sonder.notes.service import NoteReferences
from sonder.search.meaning_service import MeaningSearch
from sonder.settings import Settings
from sonder.spaces.service import Spaces


def add_knowledge_routes(app: FastAPI, database: Database, settings: Settings) -> None:
    app.add_exception_handler(LinkError, link_refused)
    app.include_router(links_router(Links(database)))
    app.include_router(maps_router(NoteMaps(database)))
    app.include_router(
        search_router(
            MeaningSearch(database, AccountModels(database, settings)),
            Spaces(database, linked_outside),
            NoteReferences(database),
        )
    )
