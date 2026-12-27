"""Notes written before search existed can be found."""

from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from tests.accounts_in_database import OWNER, add_account
from tests.conftest import empty_database, migrate

pytestmark = pytest.mark.integration


def test_existing_paragraphs_can_be_searched() -> None:
    with empty_database() as settings:
        migrate(settings, "0006")
        add_account(settings)
        engine = create_engine(sqlalchemy_url(settings.database_url))
        ids = {"note": uuid4(), "version": uuid4(), "paragraph": uuid4()}
        with engine.begin() as connection:
            connection.execute(
                text("INSERT INTO object (id, owner_id) VALUES (:note, :owner)"),
                {**ids, "owner": OWNER},
            )
            connection.execute(
                text(
                    "INSERT INTO object_version (id, object_id, number, content) "
                    "VALUES (:version, :note, 1, '{}')"
                ),
                ids,
            )
            connection.execute(
                text(
                    "INSERT INTO passage "
                    "(object_id, id, position, text, changed_in_id) "
                    "VALUES (:note, :paragraph, 0, 'written long ago', :version)"
                ),
                ids,
            )

        migrate(settings)

        with engine.connect() as connection:
            found = connection.execute(
                text(
                    "SELECT id FROM passage "
                    "WHERE search_words @@ websearch_to_tsquery('simple', 'ago')"
                )
            )
            assert found.scalars().all() == [ids["paragraph"]]
        engine.dispose()
