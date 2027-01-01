"""Gets the journal page of a day, creating it the first time."""

from collections.abc import Callable
from datetime import UTC, date, datetime
from uuid import UUID, uuid4

from pydantic import JsonValue
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId, Accounts
from sonder.database.service import Database
from sonder.notes import daily_repository, repository
from sonder.notes.daily_schemas import (
    DailyPage,
    DayPreview,
    DayPreviews,
    NoTimeZoneError,
    WrittenDays,
)
from sonder.notes.journal_day import day_in
from sonder.notes.paragraphs import paragraphs_in
from sonder.notes.schemas import Content, NewNote, Note, NoteNotFoundError
from sonder.notes.versions import create_in, to_version

Clock = Callable[[], datetime]

# Enough for one line of a calendar.
PREVIEW_LENGTH = 160


def _now() -> datetime:
    return datetime.now(UTC)


class DailyPages:
    """One page per account per day. Every method sees only the owner's pages."""

    def __init__(self, database: Database, clock: Clock = _now) -> None:
        self._database = database
        self._accounts = Accounts(database)
        self._clock = clock

    async def today(self, owner: AccountId) -> DailyPage:
        """The page of today's date in the owner's saved time zone."""
        time_zone = (await self._accounts.preferences(owner)).time_zone
        if time_zone is None:
            raise NoTimeZoneError(owner)
        return await self.page(owner, day_in(time_zone, self._clock()))

    async def written_days(
        self, owner: AccountId, first: date, last: date
    ) -> WrittenDays:
        """Which days from first to last have writing. Creates nothing."""
        async with self._database.transaction() as session:
            days = await daily_repository.days_with_words(session, owner, first, last)
        return WrittenDays(days=days)

    async def previews(self, owner: AccountId, first: date, last: date) -> DayPreviews:
        """How each written day from first to last begins. Creates nothing."""
        async with self._database.transaction() as session:
            lines = await daily_repository.first_lines(
                session, owner, first, last, PREVIEW_LENGTH
            )
        return DayPreviews(
            days=tuple(DayPreview(day=day, line=line) for day, line in lines)
        )

    async def page(self, owner: AccountId, day: date) -> DailyPage:
        """The page of that day. Asking again gives the same one."""
        async with self._database.transaction() as session:
            await daily_repository.lock_day(session, owner, day)
            note_id = await daily_repository.note_of(session, owner, day)
            if note_id is None:
                note_id = await _start_page(session, owner, day)
            return DailyPage(day=day, note=await _latest(session, owner, note_id))


async def _start_page(session: AsyncSession, owner: AccountId, day: date) -> UUID:
    """An empty note, listed as that day's page in the same transaction."""
    new = NewNote(note_id=uuid4(), version_id=uuid4(), content=_empty_document())
    await create_in(session, owner, new)
    daily_repository.add(session, owner, day, new.note_id)
    return new.note_id


def _empty_document() -> Content:
    # The editor needs one paragraph to type in, and every paragraph needs an ID.
    paragraph: dict[str, JsonValue] = {
        "type": "paragraph",
        "attrs": {"id": str(uuid4())},
    }
    return {"type": "doc", "content": [paragraph]}


async def _latest(session: AsyncSession, owner: AccountId, note_id: UUID) -> Note:
    row = await repository.latest_version(session, owner, note_id)
    if row is None:
        raise NoteNotFoundError(note_id)
    version = to_version(row)
    return Note(version=version, paragraphs=paragraphs_in(version.content))
