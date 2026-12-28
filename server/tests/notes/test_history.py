"""Listing the versions of a note, and bringing an old one back."""

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import update

from sonder.database.service import Database
from sonder.notes.service import NoteNotFoundError, Notes, Restore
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


def test_hist_1_restoring_last_weeks_version_loses_nothing(run: Run) -> None:
    paragraph = uuid4()
    new = new_note((paragraph, "as it was"))
    last_week = datetime.now(UTC) - timedelta(days=7)

    async def work(notes: Notes, database: Database) -> None:
        first = await notes.create(OWNER, new)
        async with database.transaction() as session:
            await session.execute(
                update(ObjectVersionRow)
                .where(ObjectVersionRow.id == first.id)
                .values(created_at=last_week)
            )
        second = (await notes.save(OWNER, change(first, (paragraph, "newer")))).version
        wanted = Restore(
            note_id=new.note_id,
            from_id=first.id,
            version_id=uuid4(),
            based_on_id=second.id,
        )

        restored = await notes.restore(OWNER, wanted)
        again = await notes.restore(OWNER, wanted)

        note = await notes.latest(OWNER, new.note_id)
        history = await notes.history(OWNER, new.note_id)
        assert again == restored
        assert restored.unseen is None
        assert note.version.content == first.content
        assert [one.text for one in note.paragraphs] == ["as it was"]
        assert [one.id for one in history] == [wanted.version_id, second.id, first.id]
        assert [one.based_on_id for one in history] == [second.id, first.id, None]
        assert history[-1].created_at == last_week
        kept = await notes.version(OWNER, new.note_id, second.id)
        assert kept.content == second.content

    run(work)


def test_restoring_over_an_unseen_change_reports_it(run: Run) -> None:
    paragraph = uuid4()
    new = new_note((paragraph, "one"))

    async def work(notes: Notes, _database: Database) -> None:
        first = await notes.create(OWNER, new)
        elsewhere = await notes.save(OWNER, change(first, (paragraph, "elsewhere")))

        restored = await notes.restore(
            OWNER,
            Restore(
                note_id=new.note_id,
                from_id=first.id,
                version_id=uuid4(),
                based_on_id=first.id,
            ),
        )

        assert restored.unseen == elsewhere.version

    run(work)


def test_another_account_cannot_list_or_restore(run: Run) -> None:
    mine = new_note((uuid4(), "private"))

    async def work(notes: Notes, _database: Database) -> None:
        first = await notes.create(OWNER, mine)
        wanted = Restore(
            note_id=mine.note_id,
            from_id=first.id,
            version_id=uuid4(),
            based_on_id=first.id,
        )

        with pytest.raises(NoteNotFoundError):
            await notes.history(OTHER, mine.note_id)
        with pytest.raises(NoteNotFoundError):
            await notes.restore(OTHER, wanted)

        assert len(await notes.history(OWNER, mine.note_id)) == 1

    run(work)
