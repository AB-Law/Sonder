"""Gives a test the notes module on a real database."""

import asyncio

import pytest

from sonder.database.service import Database
from sonder.notes.service import Notes
from sonder.settings import Settings
from tests.accounts_in_database import add_account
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
