"""The notes that can be linked from a note: those of its own world.

From a separate space's world, real life notes are listed too, apart, as only a
"based on" link reaches them.
"""

from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes.list_schemas import ListedNote, ListQuery, NotePage
from sonder.notes.list_service import NoteList
from sonder.notes.references import NoteReferences
from sonder.notes.tables import MAIN_WORLD_ID


class LinkChoices(NotePage):
    # The separate world linked from, which has its space's ID. Empty in real life.
    world_id: UUID | None = None
    # Real life notes a separate world's note can be based on.
    real_life: tuple[ListedNote, ...] = ()


class NoteChoices:
    """The owner's notes that fit a name, seen from one of their notes."""

    def __init__(self, database: Database) -> None:
        self._list = NoteList(database)
        self._notes = NoteReferences(database)

    async def by_name(
        self, owner: AccountId, name: str, limit: int, from_note: UUID | None
    ) -> LinkChoices:
        """A note not stored yet is in real life. No name, no real life notes."""
        world = MAIN_WORLD_ID
        if from_note is not None:
            worlds = await self._notes.worlds(owner, [from_note])
            world = worlds.get(from_note, MAIN_WORLD_ID)
        own = await self._list.page(
            owner, ListQuery(name=name, limit=limit, world_id=world)
        )
        if world == MAIN_WORLD_ID:
            return LinkChoices(notes=own.notes, next=own.next)
        real: tuple[ListedNote, ...] = ()
        if name.strip():
            query = ListQuery(name=name, limit=limit, world_id=MAIN_WORLD_ID)
            real = (await self._list.page(owner, query)).notes
        return LinkChoices(
            notes=own.notes, next=own.next, world_id=world, real_life=real
        )
