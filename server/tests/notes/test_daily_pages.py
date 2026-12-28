"""One journal page per account per day, on a real database."""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from sqlalchemy import text

from sonder.accounts.service import Accounts, Preferences, Theme
from sonder.database.service import Database
from sonder.notes.service import (
    DailyPages,
    NoteNotFoundError,
    NoteReferences,
    Notes,
    NoTimeZoneError,
)
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER
from tests.notes.builders import change

pytestmark = pytest.mark.integration

Work = Callable[[Database], Awaitable[None]]
Run = Callable[[Work], None]


@pytest.fixture
def run(two_accounts: Settings) -> Run:
    def with_database(work: Work) -> None:
        async def main() -> None:
            database = Database(two_accounts.database_url)
            try:
                async with database.transaction() as session:
                    await session.execute(text("TRUNCATE object CASCADE"))
                await live_in(database, None)
                await work(database)
            finally:
                await database.close()

        asyncio.run(main())

    return with_database


async def live_in(database: Database, time_zone: str | None) -> None:
    chosen = Preferences(theme=Theme.SYSTEM, time_zone=time_zone)
    await Accounts(database).set_preferences(OWNER, chosen)


def test_asking_twice_for_a_day_gives_one_page(run: Run) -> None:
    async def work(database: Database) -> None:
        pages = DailyPages(database)

        first = await pages.page(OWNER, date(2026, 3, 1))
        again = await pages.page(OWNER, date(2026, 3, 1))

        assert again == first
        assert [paragraph.text for paragraph in first.note.paragraphs] == [""]

    run(work)


def test_asking_at_the_same_moment_gives_one_page(run: Run) -> None:
    async def work(database: Database) -> None:
        pages = DailyPages(database)

        found = await asyncio.gather(
            *(pages.page(OWNER, date(2026, 3, 1)) for _ in range(5))
        )

        assert len({page.note.version.note_id for page in found}) == 1

    run(work)


def test_each_side_of_midnight_has_its_own_page(run: Run) -> None:
    """JOUR-1. 23:59 and 00:01 in India are the same day in UTC."""
    moments = iter(
        [
            datetime(2026, 3, 1, 18, 29, tzinfo=UTC),
            datetime(2026, 3, 1, 18, 31, tzinfo=UTC),
        ]
    )

    async def work(database: Database) -> None:
        await live_in(database, "Asia/Kolkata")
        pages = DailyPages(database, clock=lambda: next(moments))

        before = await pages.today(OWNER)
        after = await pages.today(OWNER)

        assert (before.day, after.day) == (date(2026, 3, 1), date(2026, 3, 2))
        assert before.note.version.note_id != after.note.version.note_id

    run(work)


def test_travelling_does_not_move_an_old_page(run: Run) -> None:
    """JOUR-2."""
    evening = datetime(2026, 3, 1, 18, 29, tzinfo=UTC)

    async def work(database: Database) -> None:
        await live_in(database, "Asia/Kolkata")
        pages = DailyPages(database, clock=lambda: evening)
        written = await pages.today(OWNER)

        await live_in(database, "Pacific/Auckland")
        opened = await pages.page(OWNER, written.day)

        assert opened == written
        assert (await pages.today(OWNER)).day == date(2026, 3, 2)

    run(work)


def test_today_needs_a_saved_time_zone(run: Run) -> None:
    async def work(database: Database) -> None:
        with pytest.raises(NoTimeZoneError):
            await DailyPages(database).today(OWNER)

    run(work)


def test_an_edited_page_is_returned_as_edited(run: Run) -> None:
    async def work(database: Database) -> None:
        pages = DailyPages(database)
        empty = await pages.page(OWNER, date(2026, 3, 1))
        edit = change(empty.note.version, (uuid4(), "private"))
        saved = await Notes(database).save(OWNER, edit)

        opened = await pages.page(OWNER, date(2026, 3, 1))

        assert opened.note.version == saved.version

    run(work)


def test_daily_pages_are_marked_as_journal(run: Run) -> None:
    async def work(database: Database) -> None:
        page = await DailyPages(database).page(OWNER, date(2026, 3, 1))
        note_id = page.note.version.note_id

        found = await NoteReferences(database).journal_notes(OWNER, [note_id, uuid4()])

        assert found == {note_id}

    run(work)


def test_another_account_has_its_own_page_and_cannot_see_mine(run: Run) -> None:
    async def work(database: Database) -> None:
        pages = DailyPages(database)
        mine = await pages.page(OWNER, date(2026, 3, 1))
        note_id = mine.note.version.note_id

        theirs = await pages.page(OTHER, date(2026, 3, 1))

        assert theirs.note.version.note_id != note_id
        assert not await NoteReferences(database).journal_notes(OTHER, [note_id])
        assert not await NoteReferences(database).edit_times(OTHER, [note_id])
        with pytest.raises(NoteNotFoundError):
            await Notes(database).latest(OTHER, note_id)
        assert await pages.page(OWNER, date(2026, 3, 1)) == mine

    run(work)
