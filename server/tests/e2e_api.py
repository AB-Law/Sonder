"""Runs the API for the browser tests, on a database of its own, made empty first.

Registering works only once per database, so the tests must never use yours.
"""

import os
import shutil
from pathlib import Path
from tempfile import gettempdir

import uvicorn
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from tests.conftest import SERVER

DATABASE = "sonder_e2e"
PORT = 47314
# Shared with the browser tests' worker, which reads the zips the API kept.
FILES = Path(gettempdir()) / "sonder_e2e_files"


def main() -> None:
    server_url = sqlalchemy_url(Settings().database_url)
    admin = create_engine(server_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{DATABASE}" WITH (FORCE)'))
        connection.execute(text(f'CREATE DATABASE "{DATABASE}"'))
    admin.dispose()

    url = server_url.set(drivername="postgresql", database=DATABASE)
    os.environ["SONDER_DATABASE_URL"] = url.render_as_string(hide_password=False)
    command.upgrade(Config(SERVER / "alembic.ini"), "heads")
    shutil.rmtree(FILES, ignore_errors=True)
    os.environ["SONDER_FILES_DIR"] = str(FILES)
    uvicorn.run("sonder.api.app:create_app", factory=True, port=PORT)


if __name__ == "__main__":
    main()
