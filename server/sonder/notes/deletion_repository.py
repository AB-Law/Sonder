"""The database queries for deleting a note. Each is limited to one owner."""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy import Text, cast, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.conflict_tables import ConflictChoiceRow
from sonder.notes.daily_tables import DailyPageRow
from sonder.notes.deletion_tables import DeletedNoteRow
from sonder.notes.group_tables import GroupMemberRow
from sonder.notes.inbox_tables import InboxNoteRow
from sonder.notes.privacy_tables import NotePrivacyRow
from sonder.notes.tables import ObjectRow, ObjectVersionRow, PassageRow
from sonder.notes.type_tables import FieldValueRow


async def was_deleted(session: AsyncSession, owner: AccountId, note_id: UUID) -> bool:
    return await session.get(DeletedNoteRow, (owner, note_id)) is not None


async def remove_rows(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """The caller has locked the note, so it is known to be the owner's."""
    # In this order, as each table points at one further down.
    for statement in (
        delete(FieldValueRow).where(FieldValueRow.object_id == note_id),
        delete(GroupMemberRow).where(GroupMemberRow.object_id == note_id),
        delete(DailyPageRow).where(DailyPageRow.note_id == note_id),
        delete(InboxNoteRow).where(InboxNoteRow.note_id == note_id),
        delete(NotePrivacyRow).where(NotePrivacyRow.note_id == note_id),
        delete(ConflictChoiceRow).where(ConflictChoiceRow.object_id == note_id),
        delete(PassageRow).where(PassageRow.object_id == note_id),
        delete(ObjectVersionRow).where(ObjectVersionRow.object_id == note_id),
        delete(ObjectRow).where(ObjectRow.id == note_id, ObjectRow.owner_id == owner),
    ):
        await session.execute(statement)
    session.add(DeletedNoteRow(owner_id=owner, note_id=note_id))


async def other_notes_holding(
    session: AsyncSession, owner: AccountId, note_id: UUID, texts: Collection[UUID]
) -> dict[UUID, UUID]:
    """For each ID, another note that has it in any saved version, if one does."""
    found: dict[UUID, UUID] = {}
    for wanted in texts:
        holder = await session.scalar(
            select(ObjectVersionRow.object_id)
            .join(ObjectRow, ObjectRow.id == ObjectVersionRow.object_id)
            .where(
                ObjectRow.owner_id == owner,
                ObjectRow.id != note_id,
                cast(ObjectVersionRow.content, Text).contains(str(wanted)),
            )
            .limit(1)
        )
        if holder is not None:
            found[wanted] = holder
    return found
