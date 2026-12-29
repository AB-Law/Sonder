"""Where AI is with one note."""

from enum import StrEnum
from uuid import UUID

from sqlalchemy import select

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.extraction.schemas import Status
from sonder.extraction.tables import AiJobRow


class NoteState(StrEnum):
    # Nothing has been queued, such as for a note from before AI.
    NOT_READ = "not_read"
    WAITING = "waiting"
    FAILED = "failed"
    # Marked "no AI" before it was read.
    NO_AI = "no_ai"
    READ = "read"


# The first of these that any of the note's jobs has is the note's state.
_ORDER = (
    (Status.FAILED, NoteState.FAILED),
    (Status.WAITING, NoteState.WAITING),
    (Status.DONE, NoteState.READ),
    (Status.CANCELLED, NoteState.NO_AI),
)


class NoteStates:
    def __init__(self, database: Database) -> None:
        self._database = database

    async def of_note(
        self, owner: AccountId, note_id: UUID, task: str | None = None
    ) -> NoteState:
        """With a `task`, only that task's job is looked at."""
        query = select(AiJobRow.status).where(
            AiJobRow.owner_id == owner, AiJobRow.note_id == note_id
        )
        if task is not None:
            query = query.where(AiJobRow.task == task)
        async with self._database.transaction() as session:
            found = set(await session.scalars(query))
        return next(
            (state for status, state in _ORDER if status.value in found),
            NoteState.NOT_READ,
        )
