"""Builds the FastAPI application."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from sonder.api.health import health_router
from sonder.database.service import Database
from sonder.settings import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    database = Database((settings or Settings()).database_url)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
        yield
        await database.close()

    app = FastAPI(title="Sonder", lifespan=lifespan)
    app.include_router(health_router(database))
    return app
