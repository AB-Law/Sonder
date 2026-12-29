"""Adds the routes for spaces."""

from fastapi import FastAPI

from sonder.api.spaces import space_refused, spaces_router
from sonder.api.statuses import statuses_router
from sonder.api.timeline import timeline_router
from sonder.database.service import Database
from sonder.graph.service import copy_links, linked_outside
from sonder.spaces.service import (
    SpaceError,
    Spaces,
    Splitting,
    Statuses,
    Timeline,
)


def add_space_routes(app: FastAPI, database: Database) -> None:
    app.add_exception_handler(SpaceError, space_refused)
    spaces = Spaces(database, linked_outside)
    splitting = Splitting(database, linked_outside, copy_links)
    app.include_router(spaces_router(spaces, splitting))
    app.include_router(timeline_router(Timeline(database)))
    app.include_router(statuses_router(Statuses(database)))
