"""The "Find my views" switch. It is on until you turn it off."""

from sqlalchemy.dialects.postgresql import insert

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.extraction.view_tables import ViewSwitchRow

# The name of the task, which its cost is recorded under.
VIEWS_TASK = "find_views"


class ViewSwitch:
    def __init__(self, database: Database) -> None:
        self._database = database

    async def is_on(self, owner: AccountId) -> bool:
        async with self._database.transaction() as session:
            row = await session.get(ViewSwitchRow, owner)
            return row is None or row.on

    async def turn(self, owner: AccountId, *, on: bool) -> None:
        query = insert(ViewSwitchRow).values(owner_id=owner, on=on)
        async with self._database.transaction() as session:
            await session.execute(
                query.on_conflict_do_update(
                    index_elements=[ViewSwitchRow.owner_id], set_={"on": on}
                )
            )
