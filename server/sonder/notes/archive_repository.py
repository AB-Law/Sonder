"""Reads every row the notes module keeps for one owner, for an export.

Every query is limited to one owner.
"""

from collections import defaultdict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.archive_schemas import (
    ArchivedDailyPage,
    ArchivedGroup,
    ArchivedMember,
    ArchivedNote,
    ArchivedPassage,
    ArchivedValue,
    ArchivedVersion,
)
from sonder.notes.conflict_tables import ConflictChoiceRow
from sonder.notes.daily_tables import DailyPageRow
from sonder.notes.group_schemas import GroupKind
from sonder.notes.group_tables import GroupMemberRow, GroupRow
from sonder.notes.inbox_tables import InboxNoteRow
from sonder.notes.privacy_schemas import PrivacySetting
from sonder.notes.privacy_tables import NotePrivacyRow
from sonder.notes.tables import ObjectRow, ObjectVersionRow, PassageRow
from sonder.notes.type_tables import FieldValueRow


async def notes(session: AsyncSession, owner: AccountId) -> list[ArchivedNote]:
    """Oldest first."""
    rows = await session.scalars(
        select(ObjectRow)
        .where(ObjectRow.owner_id == owner)
        .order_by(ObjectRow.created_at, ObjectRow.id)
    )
    versions = await _versions(session, owner)
    passages = await _passages(session, owner)
    values = await _values(session, owner)
    settled = await _settled(session, owner)
    privacy = await _privacy(session, owner)
    return [
        ArchivedNote(
            id=row.id,
            world_id=row.world_id,
            type_id=row.type_id,
            created_at=row.created_at,
            field_values=tuple(values[row.id]),
            versions=tuple(versions[row.id]),
            passages=tuple(passages[row.id]),
            settled=tuple(settled[row.id]),
            privacy=privacy.get(row.id, PrivacySetting.DEFAULT),
        )
        for row in rows
    ]


async def _versions(
    session: AsyncSession, owner: AccountId
) -> defaultdict[UUID, list[ArchivedVersion]]:
    rows = await session.scalars(
        select(ObjectVersionRow)
        .join(ObjectRow, ObjectRow.id == ObjectVersionRow.object_id)
        .where(ObjectRow.owner_id == owner)
        .order_by(ObjectVersionRow.number)
    )
    found: defaultdict[UUID, list[ArchivedVersion]] = defaultdict(list)
    for row in rows:
        found[row.object_id].append(
            ArchivedVersion(
                id=row.id,
                number=row.number,
                based_on_id=row.based_on_id,
                content=row.content,
                created_at=row.created_at,
            )
        )
    return found


async def _passages(
    session: AsyncSession, owner: AccountId
) -> defaultdict[UUID, list[ArchivedPassage]]:
    rows = await session.scalars(
        select(PassageRow)
        .join(ObjectRow, ObjectRow.id == PassageRow.object_id)
        .where(ObjectRow.owner_id == owner)
        .order_by(PassageRow.position, PassageRow.id)
    )
    found: defaultdict[UUID, list[ArchivedPassage]] = defaultdict(list)
    for row in rows:
        found[row.object_id].append(
            ArchivedPassage(
                id=row.id,
                position=row.position,
                text=row.text,
                changed_in_id=row.changed_in_id,
            )
        )
    return found


async def _settled(
    session: AsyncSession, owner: AccountId
) -> defaultdict[UUID, list[UUID]]:
    rows = await session.scalars(
        select(ConflictChoiceRow)
        .join(ObjectRow, ObjectRow.id == ConflictChoiceRow.object_id)
        .where(ObjectRow.owner_id == owner)
        .order_by(ConflictChoiceRow.version_id)
    )
    found: defaultdict[UUID, list[UUID]] = defaultdict(list)
    for row in rows:
        found[row.object_id].append(row.version_id)
    return found


async def _privacy(
    session: AsyncSession, owner: AccountId
) -> dict[UUID, PrivacySetting]:
    rows = await session.scalars(
        select(NotePrivacyRow).where(NotePrivacyRow.owner_id == owner)
    )
    return {row.note_id: PrivacySetting(row.setting) for row in rows}


async def _values(
    session: AsyncSession, owner: AccountId
) -> defaultdict[UUID, list[ArchivedValue]]:
    """Also the values of fields from a type the note no longer has."""
    rows = await session.scalars(
        select(FieldValueRow)
        .join(ObjectRow, ObjectRow.id == FieldValueRow.object_id)
        .where(ObjectRow.owner_id == owner)
        .order_by(FieldValueRow.field_id)
    )
    found: defaultdict[UUID, list[ArchivedValue]] = defaultdict(list)
    for row in rows:
        found[row.object_id].append(
            ArchivedValue(field_id=row.field_id, value=row.value)
        )
    return found


async def groups(
    session: AsyncSession, owner: AccountId, kind: GroupKind
) -> list[ArchivedGroup]:
    rows = await session.scalars(
        select(GroupRow)
        .where(GroupRow.owner_id == owner, GroupRow.kind == kind.value)
        .order_by(GroupRow.name_key)
    )
    members = await _members(session, owner)
    return [
        ArchivedGroup(id=row.id, name=row.name, members=tuple(members[row.id]))
        for row in rows
    ]


async def _members(
    session: AsyncSession, owner: AccountId
) -> defaultdict[UUID, list[ArchivedMember]]:
    rows = await session.scalars(
        select(GroupMemberRow)
        .where(GroupMemberRow.owner_id == owner)
        .order_by(GroupMemberRow.added_at, GroupMemberRow.object_id)
    )
    found: defaultdict[UUID, list[ArchivedMember]] = defaultdict(list)
    for row in rows:
        found[row.group_id].append(
            ArchivedMember(note_id=row.object_id, added_at=row.added_at)
        )
    return found


async def daily_pages(
    session: AsyncSession, owner: AccountId
) -> list[ArchivedDailyPage]:
    rows = await session.scalars(
        select(DailyPageRow)
        .where(DailyPageRow.owner_id == owner)
        .order_by(DailyPageRow.day)
    )
    return [ArchivedDailyPage(day=row.day, note_id=row.note_id) for row in rows]


async def inbox(session: AsyncSession, owner: AccountId) -> list[UUID]:
    rows = await session.scalars(
        select(InboxNoteRow.note_id)
        .where(InboxNoteRow.owner_id == owner)
        .order_by(InboxNoteRow.note_id)
    )
    return list(rows)
