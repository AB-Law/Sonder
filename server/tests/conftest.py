"""A throwaway database for the integration tests."""

from collections.abc import Generator, Iterator
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from pydantic import PostgresDsn
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings

SERVER = Path(__file__).resolve().parents[1]


def migrate(settings: Settings, revision: str = "head") -> None:
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("SONDER_DATABASE_URL", str(settings.database_url))
        command.upgrade(Config(SERVER / "alembic.ini"), revision)


@contextmanager
def empty_database() -> Generator[Settings]:
    """Create a database with nothing in it, and drop it afterwards."""
    server_url = sqlalchemy_url(Settings().database_url)
    name = f"sonder_test_{uuid4().hex}"
    admin = create_engine(server_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{name}"'))
    url = server_url.set(drivername="postgresql", database=name)
    settings = Settings(
        database_url=PostgresDsn(url.render_as_string(hide_password=False))
    )
    try:
        yield settings
    finally:
        with admin.connect() as connection:
            connection.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
        admin.dispose()


@pytest.fixture(scope="session")
def migrated_database() -> Iterator[Settings]:
    """One migrated database that the integration tests share."""
    with empty_database() as settings:
        migrate(settings)
        yield settings
