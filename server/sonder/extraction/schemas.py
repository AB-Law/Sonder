"""What goes into and out of the AI job queue."""

from collections.abc import Awaitable, Callable, Collection
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Protocol, runtime_checkable
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import TaskName
from sonder.notes.service import Note

# The name of the background job that runs one AI task on one note.
AI_JOB = "extraction.ai_job"

# Saves what a model found, in the queue's own transaction.
Store = Callable[[AsyncSession], Awaitable[None]]


class NoteTask(Protocol):
    """One thing AI does with a note, such as finding the people in it."""

    @property
    def name(self) -> TaskName: ...

    async def read(self, owner: AccountId, note: Note) -> Store:
        """Ask the model through the AI gateway, and save nothing yet.

        The function returned saves the answer. It is called only if the note
        has not changed meanwhile, and must replace what an earlier run saved.
        """
        ...


@runtime_checkable
class Withdraws(NoteTask, Protocol):
    """A task that keeps words from a note, which go when it is marked "no AI"."""

    async def withdraw(
        self, session: AsyncSession, owner: AccountId, note_id: UUID
    ) -> None:
        """Remove what was kept from the note."""
        ...


@runtime_checkable
class CopyTask(Withdraws, Protocol):
    """A task that keeps a local, free copy of a note, such as its meaning.

    It costs nothing to make again, so the worker fills in what is missing when
    it starts, and the copy goes when the note is marked "no AI".
    """

    async def outdated(self, owner: AccountId) -> Collection[UUID]:
        """The notes whose copy must be made again, such as for a new model."""
        ...


@dataclass(frozen=True)
class Timing:
    """How long a job waits."""

    # After the last save, so that one sitting of writing gives one job.
    pause: timedelta = timedelta(minutes=2)
    # Before looking again for a model that is off.
    model_off: timedelta = timedelta(minutes=5)
    # After each failure. One more failure than this and the job is given up.
    retries: tuple[timedelta, ...] = (
        timedelta(minutes=1),
        timedelta(minutes=5),
        timedelta(minutes=30),
        timedelta(hours=2),
    )


class Status(StrEnum):
    WAITING = "waiting"
    DONE = "done"
    FAILED = "failed"
    # The note was marked "no AI" before the job ran.
    CANCELLED = "cancelled"


class JobKey(BaseModel):
    """One job as it was queued. A later queuing has a higher ticket."""

    model_config = ConfigDict(frozen=True)

    owner: AccountId
    note_id: UUID
    task: TaskName
    ticket: int


class UnfinishedJob(BaseModel):
    """A waiting or failed job. It holds no text from the note."""

    model_config = ConfigDict(frozen=True)

    note_id: UUID
    task: TaskName
    status: Status
    # The kind of the last error, or empty.
    failure: str
    attempts: int


class FailedJob(BaseModel):
    """A job that was given up. It holds no text from the note."""

    model_config = ConfigDict(frozen=True)

    note_id: UUID
    task: TaskName
    # The kind of error, such as "ModelFailedError".
    failure: str
    failed_at: datetime
