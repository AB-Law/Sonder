"""The public side of the extraction module."""

from collections.abc import Collection
from datetime import timedelta
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.extraction import copies, repository
from sonder.extraction.connecting import ConnectionFinder
from sonder.extraction.embedding import EmbedNote
from sonder.extraction.findings import (
    Findings,
    FoundItem,
    FoundLink,
    ItemType,
    NoteChangedError,
)
from sonder.extraction.matcher import NameMatcher
from sonder.extraction.matches import Matches
from sonder.extraction.note_state import NoteState, NoteStates
from sonder.extraction.reader import NoteReader
from sonder.extraction.relating import NoteRelater, RelateNotes
from sonder.extraction.running import JobRun
from sonder.extraction.schemas import (
    AI_JOB,
    CopyTask,
    FailedJob,
    JobKey,
    NoteTask,
    Status,
    Store,
    Timing,
    UnfinishedJob,
)
from sonder.extraction.tasks import note_tasks
from sonder.extraction.unfinished import UnfinishedJobs
from sonder.extraction.wanting import Wish, schedule, want
from sonder.notes.service import every_note_id


class AiQueue:
    """The AI work that notes are waiting for. No model is called while writing."""

    def __init__(
        self,
        database: Database,
        tasks: Collection[NoteTask],
        timing: Timing | None = None,
    ) -> None:
        self._database = database
        self._tasks = {task.name: task for task in tasks}
        self._timing = timing or Timing()

    async def note_saved(self, owner: AccountId, note_id: UUID) -> None:
        """Start, or restart, the wait for a pause in writing."""
        await self._bring_up_to_date(owner, note_id)

    async def privacy_changed(self, owner: AccountId, note_id: UUID) -> None:
        """Cancel the jobs of a note now marked "no AI", or bring them back.

        Other changes need nothing here: the gateway checks who may read the
        text when the model is called, not when the job is queued.
        """
        await self._bring_up_to_date(owner, note_id)

    async def catch_up(self, owner: AccountId) -> None:
        """Queue copies that are missing or out of date. Costs no money."""
        await copies.catch_up(self._database, owner, self._tasks.values())

    async def queue_all(self, owner: AccountId) -> int:
        """Queue every note that has not had each task, and failed ones again.

        Returns the number of notes looked at.
        """
        again = (Status.CANCELLED, Status.FAILED)
        async with self._database.transaction() as session:
            note_ids = await every_note_id(session, owner)
        for note_id in note_ids:
            wish = Wish(owner, note_id, timedelta(), again)
            # One at a time, so no save waits for the whole library.
            async with self._database.transaction() as session:
                await want(session, wish, self._tasks)
        return len(note_ids)

    async def _bring_up_to_date(self, owner: AccountId, note_id: UUID) -> None:
        async with self._database.transaction() as session:
            await want(session, self._paused(owner, note_id), self._tasks)
            tasks = self._tasks.values()
            await copies.withdraw_forbidden(session, owner, note_id, tasks)

    def _paused(self, owner: AccountId, note_id: UUID) -> Wish:
        return Wish(owner, note_id, self._timing.pause)

    async def resume(self) -> None:
        """Queue every waiting job again, in case a crash lost its turn."""
        async with self._database.transaction() as session:
            for row in await repository.waiting(session):
                await schedule(session, row, timedelta())

    async def run(self, key: JobKey) -> None:
        if task := self._tasks.get(key.task):
            await JobRun(self._database, task, key, self._timing).run()

    async def failed(self, owner: AccountId) -> tuple[FailedJob, ...]:
        """The jobs that were given up, oldest first."""
        async with self._database.transaction() as session:
            return await repository.failed(session, owner)


__all__ = [
    "AI_JOB",
    "AiQueue",
    "ConnectionFinder",
    "CopyTask",
    "EmbedNote",
    "FailedJob",
    "Findings",
    "FoundItem",
    "FoundLink",
    "ItemType",
    "JobKey",
    "Matches",
    "NameMatcher",
    "NoteChangedError",
    "NoteReader",
    "NoteRelater",
    "NoteState",
    "NoteStates",
    "NoteTask",
    "RelateNotes",
    "Status",
    "Store",
    "Timing",
    "UnfinishedJob",
    "UnfinishedJobs",
    "note_tasks",
]
