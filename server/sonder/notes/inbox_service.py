"""Stores a captured thought as a note in the Inbox."""

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes import inbox_repository, repository
from sonder.notes.schemas import NewNote, NoteExistsError, Version
from sonder.notes.versions import create_in


class Inbox:
    """Captured thoughts. Every method sees only the owner's notes."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def capture(self, owner: AccountId, new: NewNote) -> Version:
        """Store a note and list it in the Inbox, both or neither.

        Sending the same one again changes nothing. A note made some other way
        is refused, so capturing never turns it into Inbox text.
        """
        async with self._database.transaction() as session:
            listed = frozenset({new.note_id})
            if await repository.lock_note(session, owner, new.note_id):
                if not await inbox_repository.inbox_notes(session, owner, listed):
                    raise NoteExistsError(new.note_id)
                return await create_in(session, owner, new)
            version = await create_in(session, owner, new)
            await inbox_repository.add(session, owner, new.note_id)
            return version
