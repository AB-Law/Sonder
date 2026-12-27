"""Endpoints to open the journal page of today or of any day.

Opening is PUT because asking makes the page if it is not there, and asking again
changes nothing. Listing the days with writing is GET.
"""

from datetime import date

from fastapi import APIRouter, HTTPException, status

from sonder.api.session import Owner
from sonder.notes.service import DailyPage, DailyPages, WrittenDays

# Enough for a month with the weeks around it.
LONGEST_RANGE_DAYS = 62


def daily_pages_router(pages: DailyPages) -> APIRouter:
    router = APIRouter(prefix="/daily-pages", tags=["daily_pages"])

    @router.get("")
    async def written_days(first: date, last: date, owner: Owner) -> WrittenDays:
        if not 0 <= (last - first).days < LONGEST_RANGE_DAYS:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT)
        return await pages.written_days(owner, first, last)

    @router.put("/today", responses={status.HTTP_409_CONFLICT: {}})
    async def today(owner: Owner) -> DailyPage:
        return await pages.today(owner)

    @router.put("/{day}")
    async def open_day(day: date, owner: Owner) -> DailyPage:
        return await pages.page(owner, day)

    return router
