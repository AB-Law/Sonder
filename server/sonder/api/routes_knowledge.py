"""Adds the routes for links between notes, their maps and search."""

from fastapi import FastAPI

from sonder.api.links import link_refused, links_router
from sonder.api.maps import maps_router
from sonder.api.search import search_router
from sonder.database.service import Database
from sonder.graph.service import LinkError, Links, NoteMaps, linked_outside
from sonder.search.service import Search
from sonder.spaces.service import Spaces


def add_knowledge_routes(app: FastAPI, database: Database) -> None:
    app.add_exception_handler(LinkError, link_refused)
    app.include_router(links_router(Links(database)))
    app.include_router(maps_router(NoteMaps(database)))
    app.include_router(
        search_router(Search(database), Spaces(database, linked_outside))
    )
