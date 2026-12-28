"""Builds the FastAPI application.

A new route goes in the `routes_*` file of its area, not here.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute

from sonder.accounts.service import Accounts
from sonder.api.accounts import accounts_router
from sonder.api.errors import invalid_request
from sonder.api.health import health_router
from sonder.api.preferences import preferences_router
from sonder.api.routes_ai import add_ai_routes
from sonder.api.routes_knowledge import add_knowledge_routes
from sonder.api.routes_library import add_library_routes
from sonder.api.routes_spaces import add_space_routes
from sonder.api.routes_writing import add_writing_routes
from sonder.api.session import SessionCookie, require_sign_in
from sonder.database.service import Database
from sonder.settings import Settings


def operation_id(route: APIRoute) -> str:
    """Names the client's function for a route: the tag, then the handler."""
    return "_".join([*(str(tag) for tag in route.tags[:1]), route.name])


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
    app.add_exception_handler(RequestValidationError, invalid_request)
    app.include_router(health_router(database))
    cookie = SessionCookie(secure=settings.secure_cookie)
    app.include_router(accounts_router(accounts, cookie))
    app.include_router(preferences_router(accounts))
    add_writing_routes(app, database)
    add_knowledge_routes(app, database)
    add_space_routes(app, database)
    add_library_routes(app, database, settings)
    add_ai_routes(app, database, settings)
    return app
