"""Puts an export's notes back, as they were, in the caller's transaction.

Every row gets the given owner, whoever the export came from.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.archive_schemas import ArchivedGroup, ArchivedNote, NotesArchive
from sonder.notes.conflict_tables import ConflictChoiceRow
from sonder.notes.daily_tables import DailyPageRow
from sonder.notes.group_schemas import GroupKind
from sonder.notes.group_tables import GroupMemberRow, GroupRow
from sonder.notes.inbox_tables import InboxNoteRow
from sonder.notes.privacy_schemas import PrivacySetting
from sonder.notes.privacy_tables import NotePrivacyRow
from sonder.notes.tables import ObjectRow, ObjectVersionRow, PassageRow
from sonder.notes.type_schemas import NoteType, UnknownFieldError
from sonder.notes.type_tables import FieldRow, FieldValueRow, NoteTypeRow


async def holds_writing(session: AsyncSession, owner: AccountId) -> bool:
    """True if the owner has any note, note type, tag or collection."""
    for column, owned_by in (
        (ObjectRow.id, ObjectRow.owner_id),
        (NoteTypeRow.id, NoteTypeRow.owner_id),
        (GroupRow.id, GroupRow.owner_id),
    ):
        if await session.scalar(select(column).where(owned_by == owner).limit(1)):
            return True
    return False


async def restore_notes_archive(
    session: AsyncSession, owner: AccountId, archive: NotesArchive
) -> None:
    """The owner must have nothing yet. Records that do not fit together raise."""
    _check_values_are_of_own_fields(archive)
    await _add_types(session, owner, archive.types)
    await _add_notes(session, owner, archive.notes)
    await _add_groups(session, owner, GroupKind.TAG, archive.tags)
    await _add_groups(session, owner, GroupKind.COLLECTION, archive.collections)
    session.add_all(
        DailyPageRow(owner_id=owner, day=page.day, note_id=page.note_id)
        for page in archive.daily_pages
    )
    session.add_all(
        InboxNoteRow(owner_id=owner, note_id=note_id) for note_id in archive.inbox
    )
    session.add_all(
        NotePrivacyRow(owner_id=owner, note_id=note.id, setting=note.privacy.value)
        for note in archive.notes
        if note.privacy is not PrivacySetting.DEFAULT
    )
    await session.flush()


def _check_values_are_of_own_fields(archive: NotesArchive) -> None:
    """The database does not stop a value from naming another account's field."""
    own = {field.id for kind in archive.types for field in kind.fields}
    used = {value.field_id for note in archive.notes for value in note.field_values}
    if not used <= own:
        raise UnknownFieldError


async def _add_types(
    session: AsyncSession, owner: AccountId, types: tuple[NoteType, ...]
) -> None:
    session.add_all(
        NoteTypeRow(id=kind.id, owner_id=owner, name=kind.name) for kind in types
    )
    await session.flush()
    session.add_all(
        FieldRow(
            id=field.id,
            type_id=kind.id,
            position=position,
            name=field.name,
            kind=field.kind.value,
            choices=list(field.choices),
        )
        for kind in types
        for position, field in enumerate(kind.fields)
    )
    await session.flush()


async def _add_notes(
    session: AsyncSession, owner: AccountId, notes: tuple[ArchivedNote, ...]
) -> None:
    session.add_all(
        ObjectRow(
            id=note.id,
            owner_id=owner,
            world_id=note.world_id,
            type_id=note.type_id,
            created_at=note.created_at,
        )
        for note in notes
    )
    await session.flush()
    for note in notes:
        await _add_text(session, note)


async def _add_text(session: AsyncSession, note: ArchivedNote) -> None:
    # A version is added after the one it was edited from.
    session.add_all(
        ObjectVersionRow(
            id=version.id,
            object_id=note.id,
            number=version.number,
            based_on_id=version.based_on_id,
            content=version.content,
            created_at=version.created_at,
        )
        for version in sorted(note.versions, key=lambda version: version.number)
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
    session.add_all(
        FieldValueRow(object_id=note.id, field_id=value.field_id, value=value.value)
        for value in note.field_values
    )


async def _add_groups(
    session: AsyncSession,
    owner: AccountId,
    kind: GroupKind,
    groups: tuple[ArchivedGroup, ...],
) -> None:
    session.add_all(
        GroupRow(id=group.id, owner_id=owner, kind=kind.value, name=group.name)
        for group in groups
    )
    await session.flush()
    session.add_all(
        GroupMemberRow(
            group_id=group.id,
            object_id=member.note_id,
            owner_id=owner,
            added_at=member.added_at,
        )
        for group in groups
        for member in group.members
    )
