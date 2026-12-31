"""Puts accounts straight into a test database, for notes to belong to."""

from sqlalchemy import create_engine, text

from sonder.accounts.service import AccountId
from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings

OWNER = AccountId(1)
# Tests of ownership add this one as well.
OTHER = AccountId(2)


def add_account(settings: Settings, account_id: AccountId = OWNER) -> None:
    """Does nothing if that account is already there."""
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO account (id, name, email, password_hash) "
                "VALUES (:id, 'Test', :email, 'not a hash') "
                "ON CONFLICT DO NOTHING"
            ),
            {"id": account_id, "email": f"{account_id}@example.com"},
        )
    engine.dispose()
