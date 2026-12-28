"""Gives a test the notes module on a real database."""

import asyncio
from collections.abc import Awaitable, Callable, Iterator

import pytest
from sqlalchemy import create_engine, text

from sonder.database.service import Database, sqlalchemy_url
from sonder.notes.service import Notes
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER, add_account
from tests.conftest import empty_database, migrate
from tests.notes.builders import Run, Work


@pytest.fixture
def run(migrated_database: Settings) -> Run:
    add_account(migrated_database)

    def with_notes(work: Work) -> None:
        async def main() -> None:
            database = Database(migrated_database.database_url)
            try:
                await work(Notes(database), database)
            finally:
                await database.close()

        asyncio.run(main())

    return with_notes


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


InboxWork = Callable[[Database], Awaitable[None]]
InboxRun = Callable[[InboxWork], None]


@pytest.fixture
def inbox_run(two_accounts: Settings) -> InboxRun:
    """Two accounts and no notes."""

    def with_database(work: InboxWork) -> None:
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
