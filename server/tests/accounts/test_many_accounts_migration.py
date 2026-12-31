"""The account that was there before keeps its number, and the next gets another."""

import pytest
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from tests.conftest import empty_database, migrate

pytestmark = pytest.mark.integration


def test_acct_31_an_existing_account_is_kept_and_a_new_one_gets_its_own_id() -> None:
    with empty_database() as settings:
        migrate(settings, "issue273")
        engine = create_engine(sqlalchemy_url(settings.database_url))
        add = text(
            "INSERT INTO account (name, email, password_hash) "
            "VALUES ('Test', :email, 'not a hash') RETURNING id"
        )
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO account (id, name, email, password_hash) "
                    "VALUES (1, 'Test', 'first@example.com', 'not a hash')"
                )
            )
        migrate(settings)
        with engine.begin() as connection:
            second = connection.execute(add, {"email": "second@example.com"}).scalar()
        engine.dispose()

    assert second == 2
