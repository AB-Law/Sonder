"""Where AI is with looking for one note's related notes."""

from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.extraction.note_state import NoteState, NoteStates
from sonder.extraction.relating import TASK

__all__ = ["TASK", "NoteState", "RelatedStates"]


class RelatedStates:
    def __init__(self, database: Database) -> None:
        self._states = NoteStates(database)

    async def of_note(self, owner: AccountId, note_id: UUID) -> NoteState:
        return await self._states.of_note(owner, note_id, TASK)
