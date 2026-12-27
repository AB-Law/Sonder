"""Gives a test the running app on a real database with no account yet."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sonder.api.app import create_app
from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings


@pytest.fixture
def client(migrated_database: Settings) -> Iterator[TestClient]:
    engine = create_engine(sqlalchemy_url(migrated_database.database_url))
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE account, sign_in CASCADE"))
    engine.dispose()
    with TestClient(create_app(migrated_database)) as test_client:
        yield test_client
