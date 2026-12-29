"""Reads and sets the status of notes in spaces. See status.md.

Switching a space's labels off only hides them: nothing here is cleared.
"""

from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes.service import NoteNotFoundError, lock_note
from sonder.spaces.schemas import Frozen
from sonder.spaces.status_schemas import NoteStatus
from sonder.spaces.tables import SpaceMemberRow, SpaceRow
from sonder.spaces.timeline_schemas import NoteNotInSpaceError


class LabelledStatus(Frozen):
    """A note's status in one space."""

    space_id: UUID
    space_name: str
    status: NoteStatus


class StatusChange(Frozen):
    status: NoteStatus


class Statuses:
    def __init__(self, database: Database) -> None:
        self._database = database

    async def of_note(self, owner: AccountId, note_id: UUID) -> list[LabelledStatus]:
        """One for each space of the note that has labels on, oldest space first."""
        async with self._database.transaction() as session:
            await _require_note(session, owner, note_id)
            rows = await session.execute(
                select(SpaceRow.id, SpaceRow.name, SpaceMemberRow.status)
                .join(SpaceMemberRow, SpaceMemberRow.space_id == SpaceRow.id)
                .where(
                    SpaceRow.owner_id == owner,
                    SpaceRow.has_status,
                    SpaceMemberRow.object_id == note_id,
                )
                .order_by(SpaceRow.created_at, SpaceRow.id)
            )
            return [
                LabelledStatus(
                    space_id=space_id, space_name=name, status=NoteStatus(status)
                )
                for space_id, name, status in rows
            ]

    async def set(
        self, owner: AccountId, space_id: UUID, note_id: UUID, change: StatusChange
    ) -> None:
        """The note has to be in the space."""
        async with self._database.transaction() as session:
            changed = await session.scalar(
                update(SpaceMemberRow)
                .where(
                    SpaceMemberRow.owner_id == owner,
                    SpaceMemberRow.space_id == space_id,
                    SpaceMemberRow.object_id == note_id,
                )
                .values(status=change.status.value)
                .returning(SpaceMemberRow.object_id)
            )
            if changed is None:
                raise NoteNotInSpaceError


async def _require_note(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    if not await lock_note(session, owner, note_id):
        raise NoteNotFoundError(note_id)
