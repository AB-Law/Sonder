"""Adds the routes for spaces."""

from fastapi import FastAPI

from sonder.api.spaces import space_refused, spaces_router
from sonder.api.statuses import statuses_router
from sonder.api.timeline import timeline_router
from sonder.database.service import Database
from sonder.extraction.contradiction_queue_service import ContradictionChecks
from sonder.graph.service import linked_outside
from sonder.spaces.service import SpaceError, Spaces, Statuses, Timeline


def add_space_routes(app: FastAPI, database: Database) -> None:
    app.add_exception_handler(SpaceError, space_refused)
    app.include_router(spaces_router(Spaces(database, linked_outside)))
    app.include_router(timeline_router(Timeline(database)))
    app.include_router(
        statuses_router(Statuses(database), ContradictionChecks(database))
    )
