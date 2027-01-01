"""Builds the FastAPI application.

A new feature's routes go in a file of its own in `features`, which is found by
itself, so that two features do not edit the same file.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute

from sonder.accounts.service import Accounts
from sonder.api.accounts import accounts_router
from sonder.api.errors import invalid_request
from sonder.api.features import add_feature_routes
from sonder.api.health import health_router
from sonder.api.limits import BodyLimit, limit_use, storage_full
from sonder.api.nosniff import NoSniff
from sonder.api.preferences import preferences_router
from sonder.api.privacy_contact import privacy_contact_router
from sonder.api.rate_limit import RateLimit
from sonder.api.routes_ai import add_ai_routes
from sonder.api.routes_knowledge import add_knowledge_routes
from sonder.api.routes_library import add_library_routes
from sonder.api.routes_spaces import add_space_routes
from sonder.api.routes_writing import add_writing_routes
from sonder.api.session import SessionCookie, require_sign_in
from sonder.database.service import Database
from sonder.library.storage_service import Storage, StorageFullError
from sonder.settings import Settings


def operation_id(route: APIRoute) -> str:
    """Names the client's function for a route: the tag, then the handler."""
    return "_".join([*(str(tag) for tag in route.tags[:1]), route.name])


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    database = Database(settings.database_url)
    accounts = Accounts(database, hosted=settings.hosted)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
        try:
            yield
        finally:
            await database.close()

    storage = Storage(database, settings)
    checks = [Depends(require_sign_in(accounts))]
    if settings.hosted:
        checks.append(Depends(limit_use(storage, RateLimit())))
    app = FastAPI(
        title="Sonder",
        lifespan=lifespan,
        generate_unique_id_function=operation_id,
        dependencies=checks,
        # The API's own page runs scripts from another company's server, on the
        # app's own address. A server on the internet does without it.
        docs_url=None if settings.hosted else "/docs",
        redoc_url=None if settings.hosted else "/redoc",
        openapi_url=None if settings.hosted else "/openapi.json",
    )
    app.add_exception_handler(RequestValidationError, invalid_request)
    app.add_exception_handler(StorageFullError, storage_full)
    if settings.hosted:
        app.add_middleware(BodyLimit)
    app.add_middleware(NoSniff)
    app.include_router(health_router(database))
    cookie = SessionCookie(secure=settings.secure_cookie)
    app.include_router(accounts_router(accounts, cookie))
    app.include_router(privacy_contact_router(settings.contact))
    app.include_router(preferences_router(accounts))
    add_writing_routes(app, database)
    add_knowledge_routes(app, database, settings)
    add_space_routes(app, database)
    add_library_routes(app, database, settings, storage)
    add_ai_routes(app, database, settings)
    add_feature_routes(app, database, settings)
    return app
