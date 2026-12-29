"""Runs one queued job: asks the model, then keeps or drops what it found."""

import logging
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.ai_gateway.service import ModelUnavailableError, NoAiError
from sonder.database.service import Database
from sonder.extraction import repository
from sonder.extraction.findings import NoteChangedError
from sonder.extraction.schemas import JobKey, NoteTask, Status, Store, Timing
from sonder.extraction.tables import AiJobRow
from sonder.extraction.wanting import Wish, schedule, want
from sonder.notes.service import Note, Notes, PrivacyLevel, current_note

logger = logging.getLogger(__name__)


class JobRun:
    """One job. Running it twice saves its result once."""

    def __init__(
        self, database: Database, task: NoteTask, key: JobKey, timing: Timing
    ) -> None:
        self._database = database
        self._task = task
        self._key = key
        self._timing = timing

    async def run(self) -> None:
        note = await self._note_to_read()
        if note is None:
            return
        try:
            store = await self._task.read(self._key.owner, note)
            await self._keep(note.version.id, store)
        except NoteChangedError:
            # Saved while it was read. That is not a failure.
            await self._read_newest()
        except NoAiError:
            await self._cancel()
        except ModelUnavailableError:
            await self._later()
        except Exception as error:
            # Only its kind: the message could quote the note.
            await self._failed(type(error).__name__)

    async def _note_to_read(self) -> Note | None:
        """None if this job was overtaken, or its note is gone or has moved on."""
        key = self._key
        async with self._database.transaction() as session:
            row = await self._row(session)
            if row is None:
                return None
            wanted = row.version_id
        note = await Notes(self._database).latest(key.owner, key.note_id)
        if note.version.id == wanted:
            return note
        async with self._database.transaction() as session:
            await self._queue_newest(session)
        return None

    async def _keep(self, version_id: UUID, store: Store) -> None:
        """Save the result, unless the note changed while the model worked."""
        key = self._key
        async with self._database.transaction() as session:
            note = await current_note(session, key.owner, key.note_id)
            row = await self._row(session)
            if note is None or row is None:
                return
            if note.level is PrivacyLevel.NO_AI:
                row.status = Status.CANCELLED.value
            elif note.version_id != version_id:
                await self._queue_newest(session)
            else:
                await store(session)
                row.status = Status.DONE.value

    async def _read_newest(self) -> None:
        async with self._database.transaction() as session:
            if await self._row(session):
                await self._queue_newest(session)

    async def _cancel(self) -> None:
        async with self._database.transaction() as session:
            if row := await self._row(session):
                row.status = Status.CANCELLED.value

    async def _later(self) -> None:
        """The model is off. This is not a failure, however often it happens."""
        async with self._database.transaction() as session:
            if row := await self._row(session):
                await schedule(session, row, self._timing.model_off)

    async def _failed(self, failure: str) -> None:
        key = self._key
        logger.warning("AI task %s on note %s: %s", key.task, key.note_id, failure)
        async with self._database.transaction() as session:
            row = await self._row(session)
            if row is None:
                return
            row.attempts += 1
            row.failure = failure
            if row.attempts > len(self._timing.retries):
                row.status = Status.FAILED.value
            else:
                await schedule(session, row, self._timing.retries[row.attempts - 1])

    async def _row(self, session: AsyncSession) -> AiJobRow | None:
        """The job's row, locked, if this run is still the one it waits for."""
        key = self._key
        row = await repository.lock_job(session, key.owner, key.note_id, key.task)
        if row is None or row.ticket != key.ticket or row.status != Status.WAITING:
            return None
        return row

    async def _queue_newest(self, session: AsyncSession) -> None:
        wish = Wish(self._key.owner, self._key.note_id, self._timing.pause)
        await want(session, wish, [self._key.task])
