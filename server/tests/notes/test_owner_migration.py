"""Notes written before they had owners go to the one account."""

from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from tests.accounts_in_database import OWNER, add_account
from tests.conftest import empty_database, migrate

pytestmark = pytest.mark.integration


def test_existing_notes_go_to_the_account() -> None:
    with empty_database() as settings:
        migrate(settings, "0003")
        add_account(settings)
        engine = create_engine(sqlalchemy_url(settings.database_url))
        with engine.begin() as connection:
            connection.execute(
                text("INSERT INTO object (id) VALUES (:id)"), {"id": uuid4()}
            )

        migrate(settings)

        with engine.connect() as connection:
            owners = connection.execute(text("SELECT owner_id FROM object"))
            assert owners.scalars().all() == [OWNER]
        engine.dispose()
