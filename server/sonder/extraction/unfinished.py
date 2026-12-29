"""The jobs a person can still do something about: waiting ones and failed ones."""

from datetime import timedelta
from uuid import UUID

from sqlalchemy import select

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.extraction import repository
from sonder.extraction.schemas import Status, UnfinishedJob
from sonder.extraction.tables import AiJobRow
from sonder.extraction.wanting import Wish, want

_UNFINISHED = (Status.FAILED.value, Status.WAITING.value)


class UnfinishedJobs:
    """What the AI settings screen lists."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def all_of(self, owner: AccountId) -> tuple[UnfinishedJob, ...]:
        """Failed ones first, then waiting ones, each oldest first."""
        query = (
            select(AiJobRow)
            .where(AiJobRow.owner_id == owner, AiJobRow.status.in_(_UNFINISHED))
            # "failed" sorts before "waiting".
            .order_by(
                AiJobRow.status, AiJobRow.updated_at, AiJobRow.note_id, AiJobRow.task
            )
        )
        async with self._database.transaction() as session:
            rows = await session.scalars(query)
            return tuple(
                UnfinishedJob(
                    note_id=row.note_id,
                    task=row.task,
                    status=Status(row.status),
                    failure=row.failure or "",
                    attempts=row.attempts,
                )
                for row in rows
            )

    async def retry(self, owner: AccountId, note_id: UUID, task: str) -> bool:
        """Queue one failed job again, now. False if there is no such job."""
        async with self._database.transaction() as session:
            row = await repository.lock_job(session, owner, note_id, task)
            if row is None or row.status != Status.FAILED.value:
                return False
            wish = Wish(owner, note_id, timedelta(), (Status.FAILED,))
            await want(session, wish, [task])
        return True
