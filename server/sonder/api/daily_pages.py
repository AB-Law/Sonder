"""Endpoints to open the journal page of today or of any day.

They are PUT because asking makes the page if it is not there, and asking again
changes nothing.
"""

from datetime import date

from fastapi import APIRouter, status

from sonder.api.session import Owner
from sonder.notes.service import DailyPage, DailyPages


def daily_pages_router(pages: DailyPages) -> APIRouter:
    router = APIRouter(prefix="/daily-pages", tags=["daily_pages"])

    @router.put("/today", responses={status.HTTP_409_CONFLICT: {}})
    async def today(owner: Owner) -> DailyPage:
        return await pages.today(owner)

    @router.put("/{day}")
    async def open_day(day: date, owner: Owner) -> DailyPage:
        return await pages.page(owner, day)

    return router
