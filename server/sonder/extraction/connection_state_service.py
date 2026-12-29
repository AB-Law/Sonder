"""Whether AI is still looking for connections, or gave up."""

from sqlalchemy import select

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.extraction.connecting import TASK
from sonder.extraction.schemas import Status
from sonder.extraction.tables import AiJobRow
from sonder.graph.schemas import Frozen


class ConnectionJobs(Frozen):
    """True if any note's job is in that state."""

    waiting: bool
    failed: bool


class ConnectionStates:
    def __init__(self, database: Database) -> None:
        self._database = database

    async def of(self, owner: AccountId) -> ConnectionJobs:
        query = (
            select(AiJobRow.status)
            .where(AiJobRow.owner_id == owner, AiJobRow.task == TASK)
            .distinct()
        )
        async with self._database.transaction() as session:
            found = set(await session.scalars(query))
        return ConnectionJobs(
            waiting=Status.WAITING.value in found,
            failed=Status.FAILED.value in found,
        )
