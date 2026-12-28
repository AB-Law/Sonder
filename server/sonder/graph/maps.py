"""Remembers where the boxes of each note's map were put."""

from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import map_repository
from sonder.graph.schemas import BoxPosition, LinkedNoteNotFoundError
from sonder.notes.service import NoteReferences


class NoteMaps:
    """Each note has a map of its own, so a box can sit elsewhere on another."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def place(
        self, owner: AccountId, map_note_id: UUID, box: BoxPosition
    ) -> BoxPosition:
        """Remember where a box is. Both notes must be yours."""
        await self._check_notes(owner, {map_note_id, box.note_id})
        async with self._database.transaction() as session:
            await map_repository.put(session, owner, map_note_id, box)
        return box

    async def positions(
        self, owner: AccountId, map_note_id: UUID
    ) -> tuple[BoxPosition, ...]:
        """The boxes that were put somewhere. The rest have no position yet."""
        await self._check_notes(owner, {map_note_id})
        async with self._database.transaction() as session:
            rows = await map_repository.on_map(session, owner, map_note_id)
        return tuple(BoxPosition(note_id=row.note_id, x=row.x, y=row.y) for row in rows)

    async def _check_notes(self, owner: AccountId, note_ids: set[UUID]) -> None:
        if len(await self._notes.names(owner, note_ids)) != len(note_ids):
            raise LinkedNoteNotFoundError(*note_ids)
