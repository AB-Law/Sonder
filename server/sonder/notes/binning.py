"""What a note's own rows hold, kept for the bin and put back from it.

Call `read_for_bin` before the note is deleted, and `put_back` to restore it.
Both run in the caller's transaction.
"""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes import repository
from sonder.notes.archive_schemas import (
    ArchivedNote,
    ArchivedPassage,
    ArchivedValue,
    ArchivedVersion,
)
from sonder.notes.conflict_tables import ConflictChoiceRow
from sonder.notes.daily_tables import DailyPageRow
from sonder.notes.deletion_tables import DeletedNoteRow
from sonder.notes.group_tables import GroupMemberRow, GroupRow
from sonder.notes.inbox_tables import InboxNoteRow
from sonder.notes.privacy_schemas import PrivacySetting
from sonder.notes.privacy_tables import NotePrivacyRow
from sonder.notes.schemas import Frozen
from sonder.notes.tables import MAIN_WORLD_ID, ObjectRow, ObjectVersionRow, PassageRow
from sonder.notes.type_tables import FieldRow, FieldValueRow, NoteTypeRow
from sonder.notes.versions import announce


class BinnedMembership(Frozen):
    """A tag or collection the note was in."""

    group_id: UUID
    added_at: datetime


class BinnedText(Frozen):
    note: ArchivedNote
    groups: tuple[BinnedMembership, ...]
    # The day whose journal page it was.
    day: date | None
    inbox: bool


async def read_for_bin(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> BinnedText:
    """The caller has locked the note, so it is known to be the owner's."""
    groups = await session.scalars(
        select(GroupMemberRow).where(
            GroupMemberRow.owner_id == owner, GroupMemberRow.object_id == note_id
        )
    )
    day = await session.scalar(
        select(DailyPageRow.day).where(
            DailyPageRow.owner_id == owner, DailyPageRow.note_id == note_id
        )
    )
    inbox = await session.get(InboxNoteRow, (owner, note_id))
    return BinnedText(
        note=await _note(session, owner, note_id),
        groups=tuple(
            BinnedMembership(group_id=row.group_id, added_at=row.added_at)
            for row in groups
        ),
        day=day,
        inbox=inbox is not None,
    )


async def _note(session: AsyncSession, owner: AccountId, note_id: UUID) -> ArchivedNote:
    row = await session.get_one(ObjectRow, note_id)
    versions = await session.scalars(
        select(ObjectVersionRow)
        .where(ObjectVersionRow.object_id == note_id)
        .order_by(ObjectVersionRow.number)
    )
    passages = await session.scalars(
        select(PassageRow).where(PassageRow.object_id == note_id)
    )
    values = await session.scalars(
        select(FieldValueRow).where(FieldValueRow.object_id == note_id)
    )
    settled = await session.scalars(
        select(ConflictChoiceRow.version_id).where(
            ConflictChoiceRow.object_id == note_id
        )
    )
    privacy = await session.scalar(
        select(NotePrivacyRow.setting).where(
            NotePrivacyRow.owner_id == owner, NotePrivacyRow.note_id == note_id
        )
    )
    return ArchivedNote(
        id=note_id,
        world_id=row.world_id,
        type_id=row.type_id,
        created_at=row.created_at,
        field_values=tuple(
            ArchivedValue(field_id=v.field_id, value=v.value) for v in values
        ),
        versions=tuple(
            ArchivedVersion(
                id=v.id,
                number=v.number,
                based_on_id=v.based_on_id,
                content=v.content,
                created_at=v.created_at,
            )
            for v in versions
        ),
        passages=tuple(
            ArchivedPassage(
                id=p.id,
                position=p.position,
                text=p.text,
                changed_in_id=p.changed_in_id,
            )
            for p in passages
        ),
        settled=tuple(settled),
        privacy=PrivacySetting(privacy) if privacy else PrivacySetting.DEFAULT,
    )


async def put_back(session: AsyncSession, owner: AccountId, kept: BinnedText) -> bool:
    """The note as it was, in the main world. Tags, types and the like that are
    gone since are left off. True if its journal day has another page by now.
    """
    note = kept.note
    await session.execute(
        delete(DeletedNoteRow).where(
            DeletedNoteRow.owner_id == owner, DeletedNoteRow.note_id == note.id
        )
    )
    await _add_note(session, owner, note)
    await _add_values(session, owner, note)
    await _add_groups(session, owner, kept)
    taken = await _add_places(session, owner, kept)
    await session.flush()
    latest = await repository.latest_version(session, owner, note.id)
    if latest is not None:
        # AI and search read it again.
        await announce(session, owner, latest)
    return taken


async def _add_note(
    session: AsyncSession, owner: AccountId, note: ArchivedNote
) -> None:
    session.add(
        ObjectRow(
            id=note.id,
            owner_id=owner,
            world_id=MAIN_WORLD_ID,
            created_at=note.created_at,
        )
    )
    await session.flush()
    # A version is added after the one it was edited from.
    for version in note.versions:
        session.add(
            ObjectVersionRow(
                id=version.id,
                object_id=note.id,
                number=version.number,
                based_on_id=version.based_on_id,
                content=version.content,
                created_at=version.created_at,
            )
        )
        await session.flush()
    session.add_all(
        PassageRow(
            object_id=note.id,
            id=passage.id,
            position=passage.position,
            text=passage.text,
            changed_in_id=passage.changed_in_id,
        )
        for passage in note.passages
    )
    session.add_all(
        ConflictChoiceRow(object_id=note.id, version_id=version_id)
        for version_id in note.settled
    )


async def _add_values(
    session: AsyncSession, owner: AccountId, note: ArchivedNote
) -> None:
    """Only of types and fields the owner still has."""
    rows = await session.execute(
        select(NoteTypeRow.id, FieldRow.id)
        .outerjoin(FieldRow, FieldRow.type_id == NoteTypeRow.id)
        .where(NoteTypeRow.owner_id == owner)
    )
    found = rows.all()
    types = {type_id for type_id, _ in found}
    fields = {field_id for _, field_id in found}
    if note.type_id in types:
        row = await session.get_one(ObjectRow, note.id)
        row.type_id = note.type_id
    session.add_all(
        FieldValueRow(object_id=note.id, field_id=v.field_id, value=v.value)
        for v in note.field_values
        if v.field_id in fields
    )


async def _add_groups(
    session: AsyncSession, owner: AccountId, kept: BinnedText
) -> None:
    own = set(
        await session.scalars(select(GroupRow.id).where(GroupRow.owner_id == owner))
    )
    session.add_all(
        GroupMemberRow(
            group_id=group.group_id,
            object_id=kept.note.id,
            owner_id=owner,
            added_at=group.added_at,
        )
        for group in kept.groups
        if group.group_id in own
    )


async def _add_places(
    session: AsyncSession, owner: AccountId, kept: BinnedText
) -> bool:
    """Its journal day, its place in the Inbox and who may read it."""
    taken = False
    setting = kept.note.privacy
    if kept.day is not None:
        taken = await session.get(DailyPageRow, (owner, kept.day)) is not None
        if taken:
            # It was private as a journal page, and stays so.
            setting = PrivacySetting.LOCAL_ONLY
        else:
            session.add(
                DailyPageRow(owner_id=owner, day=kept.day, note_id=kept.note.id)
            )
    if kept.inbox:
        session.add(InboxNoteRow(owner_id=owner, note_id=kept.note.id))
    if setting is not PrivacySetting.DEFAULT:
        session.add(
            NotePrivacyRow(owner_id=owner, note_id=kept.note.id, setting=setting.value)
        )
    return taken
