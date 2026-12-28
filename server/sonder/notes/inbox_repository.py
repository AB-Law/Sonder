"""Reads and writes `inbox_note`. Every query is limited to one owner."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.inbox_tables import InboxNoteRow


async def add(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """The same capture arriving twice at once lists the note once."""
    listing = insert(InboxNoteRow).values(owner_id=owner, note_id=note_id)
    await session.execute(listing.on_conflict_do_nothing())


async def inbox_notes(
    session: AsyncSession, owner: AccountId, note_ids: frozenset[UUID]
) -> frozenset[UUID]:
    found = await session.scalars(
        select(InboxNoteRow.note_id).where(
            InboxNoteRow.owner_id == owner, InboxNoteRow.note_id.in_(note_ids)
        )
    )
    return frozenset(found)
