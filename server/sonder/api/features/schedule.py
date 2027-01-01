"""Endpoints for the schedule: its entries, and turning it on and off."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, FastAPI, HTTPException, status

from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.schedule.service import (
    Entry,
    EntryDetails,
    EntryIdTakenError,
    EntryNotFoundError,
    Schedule,
    Schedules,
    ShownChoice,
)

# Enough for a month with the weeks around it.
LONGEST_RANGE_DAYS = 62


def add_routes(app: FastAPI, database: Database) -> None:
    router = APIRouter(prefix="/schedule", tags=["schedule"])
    schedules = Schedules(database)

    @router.get("")
    async def between(first: date, last: date, owner: Owner) -> Schedule:
        if not 0 <= (last - first).days < LONGEST_RANGE_DAYS:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT)
        return await schedules.between(owner, first, last)

    @router.put("/shown", status_code=status.HTTP_204_NO_CONTENT)
    async def show(choice: ShownChoice, owner: Owner) -> None:
        await schedules.show(owner, choice.shown)

    @router.put("/{entry_id}", responses={status.HTTP_409_CONFLICT: {}})
    async def put(entry_id: UUID, details: EntryDetails, owner: Owner) -> Entry:
        try:
            return await schedules.put(owner, entry_id, details)
        except EntryIdTakenError:
            raise HTTPException(status.HTTP_409_CONFLICT) from None

    @router.delete(
        "/{entry_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def remove(entry_id: UUID, owner: Owner) -> None:
        try:
            await schedules.remove(owner, entry_id)
        except EntryNotFoundError:
            raise HTTPException(status.HTTP_404_NOT_FOUND) from None

    app.include_router(router)
