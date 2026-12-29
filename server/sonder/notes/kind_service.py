"""What kind of note each one is: a journal page, an Inbox thought or its type."""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy import select

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes import daily_repository, inbox_repository
from sonder.notes.tables import ObjectRow

JOURNAL = "journal"
INBOX = "inbox"
# A note with no type.
PLAIN = "note"


async def note_kinds(
    database: Database, owner: AccountId, note_ids: Collection[UUID]
) -> dict[UUID, str]:
    """The kind of each of the owner's notes. A type is told by its ID."""
    query = select(ObjectRow.id, ObjectRow.type_id).where(
        ObjectRow.owner_id == owner, ObjectRow.id.in_(note_ids)
    )
    async with database.transaction() as session:
        rows = await session.execute(query)
        kinds = {note: PLAIN if kind is None else str(kind) for note, kind in rows}
        ids = frozenset(kinds)
        journal = await daily_repository.journal_notes(session, owner, ids)
        inbox = await inbox_repository.inbox_notes(session, owner, ids)
    kinds.update(dict.fromkeys(inbox, INBOX))
    kinds.update(dict.fromkeys(journal, JOURNAL))
    return kinds
