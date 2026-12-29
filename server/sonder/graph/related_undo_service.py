"""Takes back "Not related": forgets your "no" and puts the link and reason back.

Only a pair you did reject can be put back, so this makes no new AI finding.
Removing the link is `Links.remove`, in service.py.
"""

from uuid import UUID

from sqlalchemy import delete, or_

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph.found_schemas import FoundNoteNotFoundError, NothingRejectedError
from sonder.graph.found_tables import DecisionRow
from sonder.graph.related_schemas import NewRelated
from sonder.graph.related_service import RelatedNotes
from sonder.notes.service import NoteReferences, lock_note

__all__ = ["NewRelated", "RelatedUndo"]


class RelatedUndo:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)
        self._related = RelatedNotes(database)

    async def put_back(
        self, owner: AccountId, note_id: UUID, removed: NewRelated
    ) -> None:
        """Raises FoundNoteNotFoundError or NothingRejectedError."""
        other = removed.to_note_id
        ends = {note_id, other}
        worlds = await self._notes.worlds(owner, ends)
        if len(worlds) != len(ends) or len(set(worlds.values())) > 1:
            raise FoundNoteNotFoundError(note_id)
        async with self._database.transaction() as session:
            if not await lock_note(session, owner, note_id):
                raise FoundNoteNotFoundError(note_id)
            gone = await session.scalars(
                delete(DecisionRow)
                .where(
                    DecisionRow.owner_id == owner,
                    or_(
                        (DecisionRow.note_id == note_id)
                        & (DecisionRow.other_note_id == other),
                        (DecisionRow.note_id == other)
                        & (DecisionRow.other_note_id == note_id),
                    ),
                )
                .returning(DecisionRow.id)
            )
            if not gone.all():
                raise NothingRejectedError(note_id)
            await self._related.store_in(
                session, owner, note_id, (removed,), frozenset()
            )
