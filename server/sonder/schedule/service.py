"""The schedule: what is planned on which day, and whether it is turned on."""

from datetime import date
from uuid import UUID

from sonder.accounts.service import AccountId, Accounts
from sonder.database.service import Database
from sonder.schedule import repository
from sonder.schedule.archive_service import (
    holds_schedule,
    read_schedule_archive,
    restore_schedule_archive,
)
from sonder.schedule.schemas import (
    ArchivedEntry,
    Entry,
    EntryDetails,
    EntryIdTakenError,
    EntryNotFoundError,
    Schedule,
    ShownChoice,
)
from sonder.schedule.tables import ScheduleEntryRow

__all__ = [
    "ArchivedEntry",
    "Entry",
    "EntryDetails",
    "EntryIdTakenError",
    "EntryNotFoundError",
    "Schedule",
    "Schedules",
    "ShownChoice",
    "holds_schedule",
    "read_schedule_archive",
    "restore_schedule_archive",
]


class Schedules:
    """Every method sees only the owner's entries."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._accounts = Accounts(database)

    async def between(self, owner: AccountId, first: date, last: date) -> Schedule:
        shown = await self._accounts.schedule_shown(owner)
        async with self._database.transaction() as session:
            rows = await repository.between(session, owner, first, last)
        return Schedule(shown=shown, entries=tuple(_entry(row) for row in rows))

    async def show(self, owner: AccountId, shown: bool) -> None:
        """Turning it off keeps the entries."""
        await self._accounts.show_schedule(owner, shown)

    async def put(
        self, owner: AccountId, entry_id: UUID, details: EntryDetails
    ) -> Entry:
        """Adds the entry, or changes it. Sent twice, it is stored once."""
        async with self._database.transaction() as session:
            if not await repository.put(session, owner, entry_id, details):
                raise EntryIdTakenError(entry_id)
        return Entry(id=entry_id, **details.model_dump())

    async def remove(self, owner: AccountId, entry_id: UUID) -> None:
        async with self._database.transaction() as session:
            if not await repository.remove(session, owner, entry_id):
                raise EntryNotFoundError(entry_id)


def _entry(row: ScheduleEntryRow) -> Entry:
    return Entry(
        id=row.id, day=row.day, starts=row.starts, ends=row.ends, title=row.title
    )
