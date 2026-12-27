"""One account can never read or change another's notes."""

import asyncio
from collections.abc import Iterator
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, func, select, text

from sonder.accounts.service import AccountId
from sonder.database.service import Database, sqlalchemy_url
from sonder.notes.service import (
    NoteExistsError,
    NoteNotFoundError,
    Notes,
    UnknownBaseError,
    VersionIdReusedError,
)
from sonder.notes.tables import ObjectRow, ObjectVersionRow
from sonder.settings import Settings
from tests.accounts_in_database import OWNER, add_account
from tests.conftest import empty_database, migrate
from tests.notes.builders import Run, Work, change, new_note

pytestmark = pytest.mark.integration

OTHER = AccountId(2)


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    """A copy allows one account, so this database has that limit taken off."""
    with empty_database() as settings:
        migrate(settings)
        engine = create_engine(sqlalchemy_url(settings.database_url))
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE account DROP CONSTRAINT ck_account_only_one")
            )
        engine.dispose()
        add_account(settings, OWNER)
        add_account(settings, OTHER)
        yield settings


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


async def stored(database: Database) -> tuple[int, int]:
    """How many notes and versions there are, whoever owns them."""
    async with database.transaction() as session:
        notes = await session.scalars(select(func.count()).select_from(ObjectRow))
        versions = await session.scalars(
            select(func.count()).select_from(ObjectVersionRow)
        )
        return notes.one(), versions.one()


def test_another_account_cannot_read_a_note(run: Run) -> None:
    mine = new_note((uuid4(), "private"))

    async def work(notes: Notes, _database: Database) -> None:
        first = await notes.create(OWNER, mine)

        with pytest.raises(NoteNotFoundError):
            await notes.latest(OTHER, mine.note_id)
        with pytest.raises(NoteNotFoundError):
            await notes.version(OTHER, mine.note_id, first.id)

    run(work)


def test_another_account_cannot_change_a_note(run: Run) -> None:
    mine = new_note((uuid4(), "private"))

    async def work(notes: Notes, database: Database) -> None:
        first = await notes.create(OWNER, mine)
        before = await stored(database)
        overwrite = change(first, (uuid4(), "overwritten"))

        with pytest.raises(NoteNotFoundError):
            await notes.save(OTHER, overwrite)
        # Sending the owner's own requests again must not echo the text back.
        with pytest.raises(NoteExistsError):
            await notes.create(OTHER, mine)
        assert await stored(database) == before
        assert (await notes.latest(OWNER, mine.note_id)).version == first

    run(work)


def test_another_accounts_version_ids_cannot_be_used(run: Run) -> None:
    mine = new_note((uuid4(), "private"))
    theirs = new_note((uuid4(), "their own"))

    async def work(notes: Notes, database: Database) -> None:
        first = await notes.create(OWNER, mine)
        own = await notes.create(OTHER, theirs)
        before = await stored(database)
        edit = change(own, (uuid4(), "edited"))

        with pytest.raises(VersionIdReusedError):
            await notes.create(
                OTHER, new_note().model_copy(update={"version_id": first.id})
            )
        with pytest.raises(VersionIdReusedError):
            await notes.save(OTHER, edit.model_copy(update={"version_id": first.id}))
        with pytest.raises(UnknownBaseError):
            await notes.save(OTHER, edit.model_copy(update={"based_on_id": first.id}))
        with pytest.raises(NoteNotFoundError):
            await notes.version(OTHER, theirs.note_id, first.id)
        assert await stored(database) == before

    run(work)
