"""Public: asks for a contradiction check when a note is made canon.

A save queues the check like any other task. Making a note canon saves nothing,
so it is asked for here. See contradictions.md.
"""

from datetime import timedelta
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.extraction.contradicting import TASK
from sonder.extraction.schemas import Status
from sonder.extraction.wanting import Wish, want

# A check already done is done again: what is canon beside the note has changed.
_AGAIN = (Status.DONE, Status.FAILED, Status.CANCELLED)


class ContradictionChecks:
    def __init__(self, database: Database) -> None:
        self._database = database

    async def made_canon(self, owner: AccountId, note_id: UUID) -> None:
        """A "no AI" note gets no job."""
        async with self._database.transaction() as session:
            await want(session, Wish(owner, note_id, timedelta(), _AGAIN), [TASK])
