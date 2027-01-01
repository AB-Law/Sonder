"""The public side of the database module."""

from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import timedelta

from procrastinate import App, PsycopgConnector
from pydantic import PostgresDsn
from sqlalchemy import URL, MetaData, make_url, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

CONNECT_TIMEOUT_SECONDS = 5

# Never opened: it only writes jobs over a connection that a caller already has.
_job_writer = App(connector=PsycopgConnector())


@dataclass(frozen=True)
class Job:
    """Work for the background worker: the name of a task and what to pass it.

    It does not start before `delay` has passed. Of the jobs that are ready, a
    higher priority runs first. Jobs with the same lock run one at a time.
    """

    name: str
    arguments: Mapping[str, str]
    delay: timedelta = timedelta()
    priority: int = 0
    lock: str | None = None


def account_lock(owner: int) -> str:
    """For slow work, such as AI: each account has one such job running."""
    return f"account:{owner}"


async def queue_job(session: AsyncSession, job: Job) -> None:
    """Queue a job that exists only if the session's transaction commits."""
    connection = await session.connection()
    pooled = await connection.get_raw_connection()
    deferrer = _job_writer.configure_task(
        job.name,
        connection=pooled.driver_connection,
        schedule_in={"seconds": int(job.delay.total_seconds())},
        priority=job.priority,
        lock=job.lock,
        # A job waiting for later must not hold up the ones ready now.
        lock_mode="mutex",
    )
    await deferrer.defer_async(**job.arguments)


def sqlalchemy_url(database_url: PostgresDsn) -> URL:
    """Tell SQLAlchemy to use the psycopg driver for a plain PostgreSQL address."""
    return make_url(str(database_url)).set(drivername="postgresql+psycopg")


class Base(DeclarativeBase):
    """The parent of every table class, so all tables are described in one place."""

    # Predictable names let a later migration change a constraint by name.
    metadata = MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
        }
    )


class Database:
    """Owns the pool of database connections."""

    def __init__(self, database_url: PostgresDsn) -> None:
        self._engine = create_async_engine(
            sqlalchemy_url(database_url),
            connect_args={"connect_timeout": CONNECT_TIMEOUT_SECONDS},
            pool_pre_ping=True,
            # An error that is logged must not carry what was written.
            hide_parameters=True,
        )
        # Objects stay readable after the commit, without another query.
        self._sessions = async_sessionmaker(self._engine, expire_on_commit=False)

    @asynccontextmanager
    async def transaction(self) -> AsyncGenerator[AsyncSession]:
        """A session that saves everything on success and nothing on an error."""
        async with self._sessions.begin() as session:
            yield session

    @asynccontextmanager
    async def snapshot(self) -> AsyncGenerator[AsyncSession]:
        """A read-only session whose queries all see the same moment."""
        async with self._sessions() as session:
            await session.connection(
                execution_options={
                    "isolation_level": "REPEATABLE READ",
                    "postgresql_readonly": True,
                }
            )
            yield session

    async def is_reachable(self) -> bool:
        try:
            async with self._engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return False
        return True

    async def close(self) -> None:
        await self._engine.dispose()
