"""A database with two accounts, emptied of notes and jobs for each test."""

import asyncio
from collections.abc import Awaitable, Callable, Iterator

import pytest
from sqlalchemy import text

from sonder.database.service import Database
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER, add_account
from tests.conftest import empty_database, migrate
from tests.extraction.builders import FindPeople, Setup

Work = Callable[[Setup], Awaitable[None]]


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    """A database with two accounts."""
    with empty_database() as settings:
        migrate(settings)
        add_account(settings, OWNER)
        add_account(settings, OTHER)
        yield settings


@pytest.fixture
def run(two_accounts: Settings) -> Callable[[Work], None]:
    def with_setup(work: Work) -> None:
        async def main() -> None:
            database = Database(two_accounts.database_url)
            try:
                async with database.transaction() as session:
                    await session.execute(
                        text("TRUNCATE object, ai_call, procrastinate_jobs CASCADE")
                    )
                await work(Setup(two_accounts, database, FindPeople(database)))
            finally:
                await database.close()

        asyncio.run(main())

    return with_setup
