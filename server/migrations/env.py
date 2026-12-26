"""Runs database migrations against the database named in the settings."""

from alembic import context
from sqlalchemy import create_engine

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings


def run_migrations() -> None:
    engine = create_engine(sqlalchemy_url(Settings().database_url))
    with engine.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations()
