"""Which found items are merged, so that they count as one.

A family is one item and everything merged into it, at any depth. It is shown
under that item's name.
"""

from collections.abc import Iterable
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph import found_repository
from sonder.graph.found_rules import name_key
from sonder.graph.found_tables import EntityRow


class Families:
    """The owner's items as they are now."""

    def __init__(self, rows: Iterable[EntityRow]) -> None:
        self._rows = {row.id: row for row in rows}

    def get(self, entity_id: UUID) -> EntityRow | None:
        return self._rows.get(entity_id)

    def head(self, entity_id: UUID) -> EntityRow:
        """The item it counts as: itself, unless it was merged."""
        row = self._rows[entity_id]
        while row.merged_into is not None:
            row = self._rows[row.merged_into]
        return row

    def members(self, entity_id: UUID) -> tuple[EntityRow, ...]:
        head = self.head(entity_id)
        return tuple(x for x in self._rows.values() if self.head(x.id) is head)

    def named(self, entity_id: UUID, name: str) -> EntityRow:
        """The member that goes by this name, or else the item itself."""
        key = name_key(name)
        own = self._rows[entity_id]
        if name_key(own.name) == key:
            return own
        return next(
            (x for x in self.members(entity_id) if name_key(x.name) == key), own
        )


async def families(session: AsyncSession, owner: AccountId) -> Families:
    return Families(await found_repository.all_entities(session, owner))
