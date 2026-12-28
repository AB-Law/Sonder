"""Adds the routes for AI."""

from fastapi import FastAPI

from sonder.ai_gateway.service import CloudSettings, GatewayError, KeyVault
from sonder.api.ai import ai_refused, ai_router
from sonder.database.service import Database
from sonder.settings import Settings


def add_ai_routes(app: FastAPI, database: Database, settings: Settings) -> None:
    app.add_exception_handler(GatewayError, ai_refused)
    cloud = CloudSettings(database, KeyVault(settings.secret_file))
    app.include_router(ai_router(cloud))
