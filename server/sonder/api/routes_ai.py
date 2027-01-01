"""Adds the routes for AI."""

from fastapi import FastAPI

from sonder.ai_gateway.service import (
    CloudSettings,
    GatewayError,
    KeyVault,
    LocalSettings,
)
from sonder.api.ai import ai_refused, ai_router
from sonder.api.ai_jobs import ai_jobs_router
from sonder.api.ai_local import ai_local_router
from sonder.api.found import found_refused, found_router
from sonder.api.questions import questions_router
from sonder.api.rebuild import rebuild_refused, rebuild_router
from sonder.database.service import Database
from sonder.extraction.rebuild_service import (
    RebuildError,
    RebuildEstimates,
    Rebuilds,
)
from sonder.extraction.service import NoteStates, UnfinishedJobs
from sonder.graph.service import (
    Answers,
    Findings,
    FindingsError,
    FoundLists,
    PuttingBack,
)
from sonder.notes.service import NotePrivacy, NoteReferences
from sonder.settings import Settings
from sonder.spaces.about_service import models_knowing_spaces


def add_ai_routes(app: FastAPI, database: Database, settings: Settings) -> None:
    app.add_exception_handler(GatewayError, ai_refused)
    cloud = CloudSettings(
        database, KeyVault(settings.secret_file), hosted=settings.hosted
    )
    app.include_router(ai_router(cloud))
    app.include_router(ai_local_router(LocalSettings(database, settings)))
    app.include_router(
        ai_jobs_router(UnfinishedJobs(database), NoteReferences(database))
    )
    app.add_exception_handler(FindingsError, found_refused)
    found = found_router(
        NoteStates(database),
        NotePrivacy(database),
        FoundLists(database),
        Findings(database),
        PuttingBack(database),
    )
    app.include_router(found)
    app.include_router(questions_router(Answers(database)))
    _add_rebuild(app, database, settings)


def _add_rebuild(app: FastAPI, database: Database, settings: Settings) -> None:
    models = models_knowing_spaces(database, settings)
    app.add_exception_handler(RebuildError, rebuild_refused)
    rebuilds = Rebuilds(database, models)
    app.include_router(rebuild_router(rebuilds, RebuildEstimates(database, models)))
