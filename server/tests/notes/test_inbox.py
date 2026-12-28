"""Capturing thoughts into the Inbox, on a real database."""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import uuid4

import pytest
from sqlalchemy import text

from sonder.database.service import Database
from sonder.notes.service import (
    Inbox,
    NoteExistsError,
    NoteNotFoundError,
    NoteReferences,
    Notes,
)
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER
from tests.notes.builders import new_note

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
                await work(database)
            finally:
                await database.close()

        asyncio.run(main())

    return with_database


def test_a_captured_thought_is_stored_and_marked_as_inbox(run: Run) -> None:
    async def work(database: Database) -> None:
        new = new_note((uuid4(), "What if the river had a name?"))

        await Inbox(database).capture(OWNER, new)

        note = await Notes(database).latest(OWNER, new.note_id)
        assert [p.text for p in note.paragraphs] == ["What if the river had a name?"]
        found = await NoteReferences(database).inbox_notes(
            OWNER, [new.note_id, uuid4()]
        )
        assert found == {new.note_id}

    run(work)


def test_the_same_capture_sent_twice_at_once_is_stored_once(run: Run) -> None:
    async def work(database: Database) -> None:
        inbox = Inbox(database)
        new = new_note((uuid4(), "once"))

        versions = await asyncio.gather(*(inbox.capture(OWNER, new) for _ in range(5)))

        assert len({version.id for version in versions}) == 1
        assert await inbox.capture(OWNER, new) == versions[0]

    run(work)


def test_a_note_made_elsewhere_is_never_moved_into_the_inbox(run: Run) -> None:
    async def work(database: Database) -> None:
        new = new_note((uuid4(), "a finished note"))
        await Notes(database).create(OWNER, new)

        with pytest.raises(NoteExistsError):
            await Inbox(database).capture(OWNER, new)

        assert not await NoteReferences(database).inbox_notes(OWNER, [new.note_id])

    run(work)


def test_another_account_cannot_see_or_capture_over_my_thought(run: Run) -> None:
    async def work(database: Database) -> None:
        inbox = Inbox(database)
        new = new_note((uuid4(), "mine"))
        await inbox.capture(OWNER, new)

        with pytest.raises(NoteExistsError):
            await inbox.capture(OTHER, new)

        assert not await NoteReferences(database).inbox_notes(OTHER, [new.note_id])
        with pytest.raises(NoteNotFoundError):
            await Notes(database).latest(OTHER, new.note_id)

    run(work)
