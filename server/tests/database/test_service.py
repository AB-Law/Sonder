import asyncio

import pytest
from pydantic import PostgresDsn
from sqlalchemy import create_engine, text

from sonder.database.service import Database, sqlalchemy_url
from sonder.settings import Settings


async def reachable(url: PostgresDsn) -> bool:
    database = Database(url)
    try:
        return await database.is_reachable()
    finally:
        await database.close()


def test_uses_the_psycopg_driver() -> None:
    url = sqlalchemy_url(PostgresDsn("postgresql://u:p@localhost:5432/name"))

    assert url.drivername == "postgresql+psycopg"
    assert url.database == "name"


def test_a_server_that_is_not_there_is_unreachable() -> None:
    # Nothing listens on port 1.
    url = PostgresDsn("postgresql://sonder:sonder@127.0.0.1:1/sonder")

    assert asyncio.run(reachable(url)) is False


@pytest.mark.integration
def test_a_real_database_is_reachable(migrated_database: Settings) -> None:
    assert asyncio.run(reachable(migrated_database.database_url)) is True


@pytest.mark.integration
def test_the_first_migration_turns_on_pgvector(migrated_database: Settings) -> None:
    engine = create_engine(sqlalchemy_url(migrated_database.database_url))
    with engine.connect() as connection:
        found = connection.scalar(
            text("SELECT count(*) FROM pg_extension WHERE extname = 'vector'")
        )
    engine.dispose()

    assert found == 1
