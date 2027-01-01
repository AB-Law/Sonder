"""A short card for each of many notes: its name, type and tags, as a graph shows it."""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy import String, cast, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes import list_repository
from sonder.notes.daily_repository import blank_pages
from sonder.notes.kind_service import INBOX, JOURNAL, note_kinds
from sonder.notes.references import NoteReferences, first_words
from sonder.notes.schemas import Frozen
from sonder.notes.tables import ObjectRow
from sonder.notes.type_service import NoteTypes


class NoteCard(Frozen):
    # The first paragraph that has words. Empty if nothing is written.
    name: str
    # "Journal", "Inbox" or the note's type. Null for a plain note.
    type_name: str | None
    tags: tuple[str, ...]


async def world_keys(session: AsyncSession, owner: AccountId) -> dict[str, str]:
    """The world of every note the owner has, both IDs as text."""
    rows = await session.execute(
        select(cast(ObjectRow.id, String), cast(ObjectRow.world_id, String)).where(
            ObjectRow.owner_id == owner
        )
    )
    return {note_id: world_id for note_id, world_id in rows}


async def blank_page_keys(session: AsyncSession, owner: AccountId) -> set[str]:
    """The journal pages with no words, IDs as text."""
    return {str(note_id) for note_id in await blank_pages(session, owner)}


async def note_cards(
    database: Database, owner: AccountId, note_ids: Collection[UUID]
) -> dict[UUID, NoteCard]:
    """A card for each of the owner's notes that exists."""
    kinds = await note_kinds(database, owner, note_ids)
    types = {str(kind.id): kind.name for kind in await NoteTypes(database).all(owner)}
    types |= {JOURNAL: "Journal", INBOX: "Inbox"}
    titles = await NoteReferences(database).journal_titles(owner, note_ids)
    async with database.transaction() as session:
        names = await first_words(session, owner, note_ids) | titles
        tags = await list_repository.labels_of(session, owner, list(note_ids))
    return {
        note_id: NoteCard(
            name=names.get(note_id, ""),
            type_name=types.get(kind),
            tags=tuple(tags.get(note_id, ())),
        )
        for note_id, kind in kinds.items()
    }
