"""The Home page: today, recent work and unfinished ideas. Reading only."""

from typing import Annotated

from fastapi import APIRouter, FastAPI, HTTPException, Query, status

from sonder.api.session import Owner
from sonder.assistant.home_schemas import HomePage, UnfinishedPage
from sonder.assistant.home_service import UNFINISHED_SHOWN, Home
from sonder.database.service import Database
from sonder.notes.service import NoTimeZoneError

_MOST_AT_ONCE = 100


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(Home(database)))


def _router(home: Home) -> APIRouter:
    router = APIRouter(prefix="/home", tags=["home"])

    @router.get("", responses={status.HTTP_409_CONFLICT: {}})
    async def read_home(owner: Owner) -> HomePage:
        try:
            return await home.page(owner)
        except NoTimeZoneError:
            raise HTTPException(
                status.HTTP_409_CONFLICT, "Choose a time zone first."
            ) from None

    @router.get("/unfinished")
    async def more_unfinished(
        owner: Owner,
        skip: Annotated[int, Query(ge=0)] = UNFINISHED_SHOWN,
        limit: Annotated[int, Query(ge=1, le=_MOST_AT_ONCE)] = _MOST_AT_ONCE,
    ) -> UnfinishedPage:
        return await home.unfinished(owner, skip, limit)

    return router
