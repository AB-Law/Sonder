"""Public: which notes are canon together, for the contradiction check.

See status.md. Nothing here writes.
"""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import aliased

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.spaces.status_schemas import NoteStatus
from sonder.spaces.tables import SpaceMemberRow, SpaceRow


class CanonNotes:
    """Every method takes the owner, and sees that owner's spaces only."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def beside(
        self, owner: AccountId, note_id: UUID
    ) -> dict[UUID, tuple[UUID, ...]]:
        """The other canon notes of each space where this note is canon, each
        with the spaces the two share.

        A space with status labels off has no canon notes.
        """
        mine, other = aliased(SpaceMemberRow), aliased(SpaceMemberRow)
        query = (
            select(other.object_id, mine.space_id)
            .join(mine, mine.space_id == other.space_id)
            .join(SpaceRow, SpaceRow.id == mine.space_id)
            .where(
                SpaceRow.owner_id == owner,
                SpaceRow.has_status,
                mine.owner_id == owner,
                mine.object_id == note_id,
                mine.status == NoteStatus.CANON.value,
                other.owner_id == owner,
                other.object_id != note_id,
                other.status == NoteStatus.CANON.value,
            )
            .order_by(SpaceRow.created_at, SpaceRow.id)
        )
        async with self._database.transaction() as session:
            rows = await session.execute(query)
            shared: dict[UUID, tuple[UUID, ...]] = {}
            for note, space in rows:
                shared[note] = (*shared.get(note, ()), space)
            return shared
