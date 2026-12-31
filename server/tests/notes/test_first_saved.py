"""The day words were first saved in a note."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import update

from sonder.database.service import Database
from sonder.notes.first_saved_service import FirstSaved
from sonder.notes.service import Notes, Version
from sonder.notes.tables import ObjectVersionRow
from tests.accounts_in_database import OTHER, OWNER
from tests.notes.builders import change, new_note
from tests.notes.conftest import InboxRun

pytestmark = pytest.mark.integration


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


def test_words_are_dated_by_the_first_version_that_has_them(
    inbox_run: InboxRun,
) -> None:
    async def work(database: Database) -> None:
        note, year_ago, last_week = await _three_versions(Notes(database), database)

        found = await FirstSaved(database).days(
            OWNER, note, ["Leeds is grim.", "I love it.", "never written"]
        )

        assert found == {
            "Leeds is grim.": year_ago.date(),
            "I love it.": last_week.date(),
        }

    inbox_run(work)


def test_another_account_learns_nothing(inbox_run: InboxRun) -> None:
    async def work(database: Database) -> None:
        note, _, _ = await _three_versions(Notes(database), database)

        assert await FirstSaved(database).days(OTHER, note, ["Leeds is grim."]) == {}

    inbox_run(work)
