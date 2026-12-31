"""A database with two accounts, emptied for each journey."""

import asyncio
from collections.abc import Awaitable, Callable, Iterator

import pytest
from sqlalchemy import text

from sonder.database.service import Database
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER, add_account
from tests.conftest import empty_database, migrate
from tests.journeys.copy_of_sonder import Sonder

Journey = Callable[[Sonder], Awaitable[None]]


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    """A database with two accounts."""
    with empty_database() as settings:
        migrate(settings)
        add_account(settings, OWNER)
        add_account(settings, OTHER)
        secret = settings.files_dir / "secret" / "ai-keys.key"
        yield settings.model_copy(update={"secret_file": secret})


@pytest.fixture
def journey(two_accounts: Settings) -> Callable[[Journey], None]:
    def run(steps: Journey) -> None:
        async def main() -> None:
            database = Database(two_accounts.database_url)
            try:
                async with database.transaction() as session:
                    await session.execute(
                        text(
                            "TRUNCATE object, entity, decision, ai_set, ai_call, "
                            "ai_key, ai_setting, procrastinate_jobs CASCADE"
                        )
                    )
                await steps(Sonder(two_accounts, database))
            finally:
                await database.close()

        asyncio.run(main())

    return run
