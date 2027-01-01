"""Public: which spaces chosen notes are in, and which notes are drafts.

For the Home page and the Library. Nothing here writes. Where one name is asked
for, a note in several spaces is given that of the oldest one.
"""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy import ColumnElement, select

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.spaces.status_schemas import NoteStatus
from sonder.spaces.tables import SpaceMemberRow, SpaceRow


class Memberships:
    """The owner's spaces. Another account's spaces are not there."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def spaces_of(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> dict[UUID, str]:
        """A space name for each of these notes that is in one."""
        return await self._names(owner, SpaceMemberRow.object_id.in_(note_ids))

    async def all_names_of(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> dict[UUID, list[str]]:
        """Every space name of each of these notes, oldest space first."""
        query = (
            select(SpaceMemberRow.object_id, SpaceRow.name)
            .join(SpaceRow, SpaceRow.id == SpaceMemberRow.space_id)
            .where(
                SpaceRow.owner_id == owner,
                SpaceMemberRow.owner_id == owner,
                SpaceMemberRow.object_id.in_(note_ids),
            )
            .order_by(SpaceRow.created_at, SpaceRow.id)
        )
        names: dict[UUID, list[str]] = {}
        async with self._database.transaction() as session:
            for note_id, name in await session.execute(query):
                names.setdefault(note_id, []).append(name)
        return names

    async def notes_in(
        self, owner: AccountId, space_id: UUID | None = None
    ) -> tuple[UUID, ...]:
        """The notes in this space, or in any space at all."""
        query = select(SpaceMemberRow.object_id).where(SpaceMemberRow.owner_id == owner)
        if space_id is not None:
            query = query.where(SpaceMemberRow.space_id == space_id)
        async with self._database.transaction() as session:
            return tuple(await session.scalars(query.distinct()))

    async def drafts(self, owner: AccountId) -> dict[UUID, str]:
        """Every draft in a space with status labels on, and that space's name.

        With labels off a note is still stored as a draft, but its writer never
        sees that, so it does not count.
        """
        return await self._names(
            owner,
            SpaceRow.has_status.is_(True),
            SpaceMemberRow.status == NoteStatus.DRAFT.value,
        )

    async def _names(
        self, owner: AccountId, *only: ColumnElement[bool]
    ) -> dict[UUID, str]:
        query = (
            select(SpaceMemberRow.object_id, SpaceRow.name)
            .join(SpaceRow, SpaceRow.id == SpaceMemberRow.space_id)
            .where(SpaceRow.owner_id == owner, SpaceMemberRow.owner_id == owner, *only)
            # The oldest space comes last, so it is the one the dict keeps.
            .order_by(SpaceRow.created_at.desc(), SpaceRow.id.desc())
        )
        async with self._database.transaction() as session:
            rows = await session.execute(query)
            return {note_id: name for note_id, name in rows}
