"""Public: what the graphs ask of spaces. Nothing here writes."""

from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.spaces import repository
from sonder.spaces.schemas import SpaceNotFoundError


class GraphMembers:
    """The owner's spaces. Another account's spaces are not there."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def of_space(self, owner: AccountId, space_id: UUID) -> list[UUID]:
        """Raises SpaceNotFoundError if there is no such space."""
        async with self._database.transaction() as session:
            if await repository.space_by_id(session, owner, space_id) is None:
                raise SpaceNotFoundError(space_id)
            rows = await repository.members(session, owner, space_id)
            return [row.object_id for row in rows]

    async def separate(self, owner: AccountId) -> dict[UUID, str]:
        """The name of each separate space, by its world's ID, which is its own."""
        async with self._database.transaction() as session:
            return await repository.separate_names(session, owner)
