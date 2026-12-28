"""A database made for one run and dropped afterwards. Your own is not touched."""

import os
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from alembic import command
from alembic.config import Config
from pydantic import PostgresDsn
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings

SERVER = Path(__file__).resolve().parents[1]
URL_VARIABLE = "SONDER_DATABASE_URL"


def migrate(settings: Settings, revision: str = "heads") -> None:
    before = os.environ.get(URL_VARIABLE)
    os.environ[URL_VARIABLE] = str(settings.database_url)
    try:
        command.upgrade(Config(SERVER / "alembic.ini"), revision)
    finally:
        if before is None:
            del os.environ[URL_VARIABLE]
        else:
            os.environ[URL_VARIABLE] = before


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
