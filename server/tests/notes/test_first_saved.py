"""The day words were first saved in a note."""

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import update

from sonder.database.service import Database
from sonder.notes.first_saved_service import FirstSaved
from sonder.notes.service import Notes, Version
from sonder.notes.tables import ObjectVersionRow
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER
from tests.notes.builders import Run, Work, change, new_note

pytestmark = pytest.mark.integration


@pytest.fixture
def run(two_accounts: Settings) -> Run:
    def with_notes(work: Work) -> None:
        async def main() -> None:
            database = Database(two_accounts.database_url)
            try:
                await work(Notes(database), database)
            finally:
                await database.close()

        asyncio.run(main())

    return with_notes


async def _age(database: Database, version: Version, days: int) -> datetime:
    then = datetime.now(UTC) - timedelta(days=days)
    async with database.transaction() as session:
        await session.execute(
            update(ObjectVersionRow)
            .where(ObjectVersionRow.id == version.id)
            .values(created_at=then)
        )
    return then


async def _three_versions(
    notes: Notes, database: Database
) -> tuple[UUID, datetime, datetime]:
    paragraph = uuid4()
    first = await notes.create(OWNER, new_note((paragraph, "Leeds is grim.")))
    year_ago = await _age(database, first, 365)
    both = "Leeds is grim. I love it."
    second = (await notes.save(OWNER, change(first, (paragraph, both)))).version
    last_week = await _age(database, second, 7)
    # Moved to another paragraph: the words are no newer for that.
    await notes.save(OWNER, change(second, (uuid4(), both)))
    return first.note_id, year_ago, last_week


def test_words_are_dated_by_the_first_version_that_has_them(run: Run) -> None:
    async def work(notes: Notes, database: Database) -> None:
        note, year_ago, last_week = await _three_versions(notes, database)

        found = await FirstSaved(database).days(
            OWNER, note, ["Leeds is grim.", "I love it.", "never written"]
        )

        assert found == {
            "Leeds is grim.": year_ago.date(),
            "I love it.": last_week.date(),
        }

    run(work)


def test_another_account_learns_nothing(run: Run) -> None:
    async def work(notes: Notes, database: Database) -> None:
        note, _, _ = await _three_versions(notes, database)

        assert await FirstSaved(database).days(OTHER, note, ["Leeds is grim."]) == {}

    run(work)
