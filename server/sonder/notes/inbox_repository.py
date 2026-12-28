"""Reads and writes `inbox_note`. Every query is limited to one owner."""

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.inbox_tables import InboxNoteRow
from sonder.notes.tables import ObjectRow, PassageRow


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


async def remove(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    await session.execute(
        delete(InboxNoteRow).where(
            InboxNoteRow.owner_id == owner, InboxNoteRow.note_id == note_id
        )
    )


async def captured(
    session: AsyncSession, owner: AccountId
) -> Sequence[tuple[UUID, datetime]]:
    """Each thought still in the Inbox and when it was captured, newest first."""
    rows = await session.execute(
        select(ObjectRow.id, ObjectRow.created_at)
        .join(InboxNoteRow, InboxNoteRow.note_id == ObjectRow.id)
        .where(InboxNoteRow.owner_id == owner, ObjectRow.owner_id == owner)
        .order_by(ObjectRow.created_at.desc(), ObjectRow.id)
    )
    return [(note_id, created_at) for note_id, created_at in rows]


async def paragraphs(
    session: AsyncSession, owner: AccountId, note_ids: Sequence[UUID]
) -> dict[UUID, list[str]]:
    """The words of each of these notes, a paragraph at a time."""
    rows = await session.execute(
        select(PassageRow.object_id, PassageRow.text)
        .join(ObjectRow, ObjectRow.id == PassageRow.object_id)
        .where(
            ObjectRow.owner_id == owner,
            PassageRow.object_id.in_(note_ids),
            PassageRow.position.is_not(None),
        )
        .order_by(PassageRow.object_id, PassageRow.position)
    )
    found: dict[UUID, list[str]] = {}
    for note_id, words in rows:
        found.setdefault(note_id, []).append(words)
    return found
