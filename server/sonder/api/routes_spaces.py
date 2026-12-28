"""Adds the routes for spaces."""

from fastapi import FastAPI

from sonder.api.spaces import space_refused, spaces_router
from sonder.database.service import Database
from sonder.graph.service import linked_outside
from sonder.spaces.service import SpaceError, Spaces


def add_space_routes(app: FastAPI, database: Database) -> None:
    app.add_exception_handler(SpaceError, space_refused)
    app.include_router(spaces_router(Spaces(database, linked_outside)))
