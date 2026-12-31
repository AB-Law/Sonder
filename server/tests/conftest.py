"""The throwaway database of the integration tests, and the app running on one."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from evals.throwaway import SERVER, empty_database, migrate
from sonder.api.app import create_app
from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings

# Other tests import these from here.
__all__ = ["SERVER", "empty_database", "migrate"]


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
        connection.execute(text("TRUNCATE account, sign_in RESTART IDENTITY CASCADE"))
    engine.dispose()
    with TestClient(create_app(migrated_database)) as test_client:
        yield test_client
