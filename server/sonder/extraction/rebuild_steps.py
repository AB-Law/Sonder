"""One background job of a rebuild: read the next note, then queue the next job."""

import logging
from datetime import timedelta
from uuid import UUID

from sonder.ai_gateway.service import (
    AccountModels,
    CapReachedError,
    KeyRejectedError,
    KeyUnreadableError,
    ModelUnavailableError,
    NoKeyError,
    UnpricedModelError,
)
from sonder.database.service import Database
from sonder.extraction import rebuild_progress
from sonder.extraction.findings import NoteChangedError
from sonder.extraction.rebuild_reading import RebuildReader
from sonder.extraction.rebuild_schemas import (
    Choice,
    RebuildState,
    StepKey,
    StepTiming,
)
from sonder.notes.service import NoteNotFoundError

logger = logging.getLogger(__name__)

# Failures in a row before a note is given up on.
MOST_ATTEMPTS = 3

# No model answers. The person can fix it, and it is tried again meanwhile.
_OFF = (
    ModelUnavailableError,
    KeyRejectedError,
    KeyUnreadableError,
    NoKeyError,
    UnpricedModelError,
)


class RebuildSteps:
    def __init__(
        self,
        database: Database,
        models: AccountModels,
        timing: StepTiming | None = None,
    ) -> None:
        self._database = database
        self._reader = RebuildReader(database, models)
        self._timing = timing or StepTiming()

    async def run(self, key: StepKey) -> None:
        """Running it twice, or after a later one was queued, changes nothing."""
        found = await self._next(key)
        if found is None:
            return
        choice, note_id = found
        try:
            await self._reader.read(key, choice, note_id)
        except CapReachedError:
            await self._wait(key, RebuildState.PAUSED_LIMIT, self._timing.cap)
        except _OFF:
            await self._wait(key, RebuildState.STOPPED, self._timing.model_off)
        except (NoteChangedError, NoteNotFoundError):
            # Saved or deleted while it was read. That is not a failure.
            await self._wait(key, RebuildState.READING, self._timing.failure)
        except Exception as error:
            # Only its kind: the message could quote the note.
            logger.warning("Rebuild of note %s: %s", note_id, type(error).__name__)
            await self._failed(key, note_id)
        else:
            await self._go_on(key)

    async def _next(self, key: StepKey) -> tuple[Choice, UUID] | None:
        """None if there is nothing for this job to do."""
        async with self._database.transaction() as session:
            row = await rebuild_progress.locked(session, key.owner)
            if row is None or row.set_id != key.set_id or row.ticket != key.ticket:
                return None
            if row.state == RebuildState.READY.value:
                return None
            progress = await rebuild_progress.of(session, key.owner, key.set_id)
            if not progress.waiting:
                row.state = RebuildState.READY.value
                return None
            return Choice(row.choice), progress.waiting[0]

    async def _go_on(self, key: StepKey) -> None:
        async with self._database.transaction() as session:
            row = await rebuild_progress.locked(session, key.owner)
            if row is None or row.ticket != key.ticket:
                return
            row.attempts = 0
            row.state = RebuildState.READING.value
            progress = await rebuild_progress.of(session, key.owner, key.set_id)
            if progress.waiting:
                await rebuild_progress.schedule(session, row)
            else:
                row.state = RebuildState.READY.value

    async def _wait(self, key: StepKey, state: RebuildState, delay: timedelta) -> None:
        async with self._database.transaction() as session:
            row = await rebuild_progress.locked(session, key.owner)
            if row is None or row.ticket != key.ticket:
                return
            row.state = state.value
            await rebuild_progress.schedule(session, row, delay.total_seconds())

    async def _failed(self, key: StepKey, note_id: UUID) -> None:
        async with self._database.transaction() as session:
            row = await rebuild_progress.locked(session, key.owner)
            if row is None or row.ticket != key.ticket:
                return
            row.attempts += 1
            last = row.attempts >= MOST_ATTEMPTS
        if not last:
            await self._wait(key, RebuildState.READING, self._timing.failure)
            return
        await self._reader.give_up(key, key.owner, note_id)
        await self._go_on(key)
