"""Decides what a note is waiting for, inside a transaction the caller opens."""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Job, account_lock, queue_job
from sonder.extraction import repository
from sonder.extraction.schemas import AI_JOB, Status
from sonder.extraction.tables import AiJobRow
from sonder.notes.service import PrivacyLevel, current_note

# Behind saves and other quick jobs, so a long line of AI work holds up none.
AI_PRIORITY = -1


async def schedule(session: AsyncSession, row: AiJobRow, delay: timedelta) -> None:
    """Queue the row's job. Any job queued for it before now does nothing."""
    row.ticket += 1
    key = repository.key_of(row)
    arguments = {name: str(value) for name, value in key.model_dump().items()}
    lock = account_lock(row.owner_id)
    await queue_job(session, Job(AI_JOB, arguments, delay, AI_PRIORITY, lock))


@dataclass(frozen=True)
class Wish:
    """Which note to bring up to date, and how.

    A job for the newest version is left alone, unless its status is in `again`.
    """

    owner: AccountId
    note_id: UUID
    delay: timedelta
    again: tuple[Status, ...] = (Status.CANCELLED,)


async def want(session: AsyncSession, wish: Wish, tasks: Collection[str]) -> None:
    """Bring the note's jobs up to date. Asking twice changes nothing."""
    note = await current_note(session, wish.owner, wish.note_id)
    if note is None:
        return
    for task in tasks:
        row = await repository.lock_job(session, wish.owner, wish.note_id, task)
        if note.level is PrivacyLevel.NO_AI:
            _cancel(row)
        elif row is None:
            row = _new_row(wish, task, note.version_id)
            session.add(row)
            await schedule(session, row, wish.delay)
        elif row.version_id != note.version_id or row.status in wish.again:
            _reopen(row, note.version_id)
            await schedule(session, row, wish.delay)


def _cancel(row: AiJobRow | None) -> None:
    if row is not None and row.status == Status.WAITING.value:
        row.status = Status.CANCELLED.value


def _reopen(row: AiJobRow, version_id: UUID) -> None:
    row.version_id = version_id
    row.status = Status.WAITING.value
    row.attempts = 0
    row.failure = None


def _new_row(wish: Wish, task: str, version_id: UUID) -> AiJobRow:
    return AiJobRow(
        note_id=wish.note_id,
        task=task,
        owner_id=wish.owner,
        version_id=version_id,
        status=Status.WAITING.value,
        ticket=0,
        attempts=0,
    )
