"""Builds the FastAPI application."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.routing import APIRoute

from sonder.api.health import health_router
from sonder.database.service import Database
from sonder.settings import Settings


def operation_id(route: APIRoute) -> str:
    """Names the client's function for a route: the tag, then the handler."""
    return "_".join([*(str(tag) for tag in route.tags[:1]), route.name])


def create_app(settings: Settings | None = None) -> FastAPI:
    database = Database((settings or Settings()).database_url)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
        yield
        await database.close()

    app = FastAPI(
        title="Sonder", lifespan=lifespan, generate_unique_id_function=operation_id
    )
    app.include_router(health_router(database))
    return app
