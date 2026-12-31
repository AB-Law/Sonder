"""Runs the API for the browser tests, on a database of its own, made empty first.

Registering works only once per database, so the tests must never use yours.
"""

import os
from tempfile import TemporaryDirectory

import uvicorn
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from tests.conftest import SERVER

DATABASE = "sonder_e2e"
PORT = 47314
# Nothing listens here unless a test starts its pretend model.
OLLAMA = "http://127.0.0.1:47315"


def main() -> None:
    server_url = sqlalchemy_url(Settings().database_url)
    admin = create_engine(server_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{DATABASE}" WITH (FORCE)'))
        connection.execute(text(f'CREATE DATABASE "{DATABASE}"'))
    admin.dispose()

    url = server_url.set(drivername="postgresql", database=DATABASE)
    os.environ["SONDER_DATABASE_URL"] = url.render_as_string(hide_password=False)
    os.environ["SONDER_OLLAMA_URL"] = OLLAMA
    command.upgrade(Config(SERVER / "alembic.ini"), "heads")
    with TemporaryDirectory() as files:
        os.environ["SONDER_FILES_DIR"] = files
        uvicorn.run("sonder.api.app:create_app", factory=True, port=PORT)


if __name__ == "__main__":
    main()
