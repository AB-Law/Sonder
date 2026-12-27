"""The app on a database with two signed-in accounts, to test who sees what."""

from collections.abc import Generator, Iterator
from contextlib import contextmanager

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sonder.accounts.tokens import token_hash
from sonder.api.app import create_app
from sonder.api.session import COOKIE_NAME
from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from tests.conftest import empty_database, migrate

# Sign-in tokens, one for each account.
MINE = "my browser"
THEIRS = "their browser"


@contextmanager
def two_signed_in_accounts() -> Generator[Settings]:
    """A copy allows one account, so this database has that limit taken off.

    Sign-in only knows the first account, so both sessions are stored directly.
    """
    with empty_database() as settings:
        migrate(settings)
        engine = create_engine(sqlalchemy_url(settings.database_url))
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE account DROP CONSTRAINT ck_account_only_one")
            )
            for account_id, token in enumerate((MINE, THEIRS), start=1):
                connection.execute(
                    text(
                        "INSERT INTO account (id, name, email, password_hash) "
                        "VALUES (:id, 'Test', :email, 'not a hash')"
                    ),
                    {"id": account_id, "email": f"{account_id}@example.com"},
                )
                connection.execute(
                    text(
                        "INSERT INTO sign_in (token_hash, account_id, expires_at) "
                        "VALUES (:hash, :id, now() + interval '1 hour')"
                    ),
                    {"id": account_id, "hash": token_hash(token)},
                )
        engine.dispose()
        yield settings


def signed_in(settings: Settings, token: str) -> Iterator[TestClient]:
    with TestClient(create_app(settings), cookies={COOKIE_NAME: token}) as client:
        yield client
