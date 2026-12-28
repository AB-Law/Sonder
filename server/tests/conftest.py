"""A throwaway database for the integration tests, and the app running on one."""

from collections.abc import Generator, Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import PostgresDsn
from sqlalchemy import create_engine, text

from sonder.api.app import create_app
from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings

SERVER = Path(__file__).resolve().parents[1]


def migrate(settings: Settings, revision: str = "heads") -> None:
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
    database_url = PostgresDsn(url.render_as_string(hide_password=False))
    try:
        with TemporaryDirectory() as files:
            yield Settings(database_url=database_url, files_dir=Path(files))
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


@pytest.fixture
def client(migrated_database: Settings) -> Iterator[TestClient]:
    """The app on a database with no account yet."""
    engine = create_engine(sqlalchemy_url(migrated_database.database_url))
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE account, sign_in CASCADE"))
    engine.dispose()
    with TestClient(create_app(migrated_database)) as test_client:
        yield test_client
