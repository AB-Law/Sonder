"""Public: the Home page's data. It reads, never writes, and calls no model."""

from collections.abc import Callable
from datetime import UTC, datetime

from sonder.accounts.service import AccountId
from sonder.assistant.home_schemas import (
    HomePage,
    RecentWork,
    Today,
    UnfinishedPage,
)
from sonder.assistant.unfinished import Unfinished
from sonder.database.service import Database
from sonder.notes.recent_service import RecentNotes
from sonder.notes.service import NoteReferences
from sonder.spaces.membership_service import Memberships

RECENT_SHOWN = 10
UNFINISHED_SHOWN = 5

Clock = Callable[[], datetime]


def _now() -> datetime:
    return datetime.now(UTC)


class Home:
    """Every method sees only the owner's notes."""

    def __init__(self, database: Database, clock: Clock = _now) -> None:
        self._recent = RecentNotes(database)
        self._notes = NoteReferences(database)
        self._spaces = Memberships(database)
        self._unfinished = Unfinished(database)
        self._clock = clock

    async def page(self, owner: AccountId) -> HomePage:
        """Raises `NoTimeZoneError` if the owner has no saved time zone."""
        return HomePage(
            today=await self._today(owner),
            recent=await self._recent_work(owner),
            unfinished=await self.unfinished(owner, 0, UNFINISHED_SHOWN),
        )

    async def unfinished(
        self, owner: AccountId, skip: int, limit: int
    ) -> UnfinishedPage:
        ideas = await self._unfinished.ideas(owner, self._clock())
        end = skip + limit
        return UnfinishedPage(ideas=ideas[skip:end], more=len(ideas) > end)

    async def _today(self, owner: AccountId) -> Today:
        page = await self._recent.todays_page(owner, self._clock())
        ids = [] if page.note_id is None else [page.note_id]
        names = await self._notes.names(owner, ids)
        first_line = "".join(names.values())
        return Today(day=page.day, written=first_line != "", first_line=first_line)

    async def _recent_work(self, owner: AccountId) -> tuple[RecentWork, ...]:
        notes = await self._recent.latest(owner, RECENT_SHOWN)
        spaces = await self._spaces.spaces_of(owner, [note.note_id for note in notes])
        return tuple(
            RecentWork(
                note_id=note.note_id,
                name=note.name,
                preview=note.name if note.journal_day else note.preview,
                type_name=note.type_name,
                space_name=spaces.get(note.note_id),
                journal_day=note.journal_day,
                edited_at=note.edited_at,
            )
            for note in notes
        )
