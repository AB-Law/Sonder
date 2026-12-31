"""What one task's cloud calls cost this month. It counts against the same cap."""

from datetime import UTC, datetime

from sqlalchemy import func, select

from sonder.accounts.service import AccountId
from sonder.ai_gateway.schemas import Place, TaskName
from sonder.ai_gateway.tables import AiCallRow
from sonder.database.service import Database


class TaskSpending:
    def __init__(self, database: Database) -> None:
        self._database = database

    async def this_month(self, owner: AccountId, task: TaskName) -> int:
        """In millionths of a US dollar. A month is a calendar month in UTC."""
        start = datetime.now(UTC).replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        )
        query = select(func.sum(AiCallRow.cost_microdollars)).where(
            AiCallRow.owner_id == owner,
            AiCallRow.task == task,
            AiCallRow.place == Place.CLOUD.value,
            AiCallRow.created_at >= start,
        )
        async with self._database.transaction() as session:
            return int(await session.scalar(query) or 0)
