"""The public side of the database module."""

from pydantic import PostgresDsn
from sqlalchemy import URL, make_url, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import create_async_engine

CONNECT_TIMEOUT_SECONDS = 5


def sqlalchemy_url(database_url: PostgresDsn) -> URL:
    """Tell SQLAlchemy to use the psycopg driver for a plain PostgreSQL address."""
    return make_url(str(database_url)).set(drivername="postgresql+psycopg")


class Database:
    """Owns the pool of database connections."""

    def __init__(self, database_url: PostgresDsn) -> None:
        self._engine = create_async_engine(
            sqlalchemy_url(database_url),
            connect_args={"connect_timeout": CONNECT_TIMEOUT_SECONDS},
            pool_pre_ping=True,
        )

    async def is_reachable(self) -> bool:
        try:
            async with self._engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return False
        return True

    async def close(self) -> None:
        await self._engine.dispose()
