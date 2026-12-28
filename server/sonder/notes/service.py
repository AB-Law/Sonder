"""The public side of the notes module."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes import repository
from sonder.notes.archive_schemas import (
    ArchivedDailyPage,
    ArchivedGroup,
    ArchivedMember,
    ArchivedNote,
    ArchivedPassage,
    ArchivedValue,
    ArchivedVersion,
    NotesArchive,
)
from sonder.notes.archive_service import read_notes_archive
from sonder.notes.daily_schemas import DailyPage, NoTimeZoneError, WrittenDays
from sonder.notes.daily_service import DailyPages
from sonder.notes.group_schemas import (
    Group,
    GroupedNote,
    GroupExistsError,
    GroupKind,
    GroupNotFoundError,
    NewGroup,
)
from sonder.notes.group_service import NoteGroups
from sonder.notes.inbox_schemas import (
    NotInInboxError,
    Sorting,
    Title,
    WaitingThought,
)
from sonder.notes.inbox_service import Inbox
from sonder.notes.list_schemas import (
    InvalidCursorError,
    ListedNote,
    ListOrder,
    ListQuery,
    NotePage,
)
from sonder.notes.list_service import NoteList
from sonder.notes.paragraphs import paragraphs_in
from sonder.notes.references import NoteReferences, ParagraphKey
from sonder.notes.schemas import (
    NOTE_SAVED_JOB,
    Change,
    Content,
    InvalidContentError,
    NewNote,
    Note,
    NoteError,
    NoteExistsError,
    NoteNotFoundError,
    NoteSaved,
    Paragraph,
    Saved,
    UnknownBaseError,
    Version,
    VersionIdReusedError,
)
from sonder.notes.tables import ObjectVersionRow
from sonder.notes.text_search import NoteTextSearch, TextMatch, TextQuery
from sonder.notes.type_schemas import (
    FieldDefinition,
    FieldExistsError,
    FieldKind,
    FieldValue,
    InvalidValueError,
    NewNoteType,
    NoteProperties,
    NoteType,
    NoteTypeExistsError,
    NoteTypeNotFoundError,
    TypeChoice,
    UnknownFieldError,
    ValueChanges,
)
from sonder.notes.type_service import NoteTypes
from sonder.notes.versions import (
    add_version,
    announce,
    check_same,
    create_in,
    new_row,
    to_version,
)

__all__ = [
    "NOTE_SAVED_JOB",
    "ArchivedDailyPage",
    "ArchivedGroup",
    "ArchivedMember",
    "ArchivedNote",
    "ArchivedPassage",
    "ArchivedValue",
    "ArchivedVersion",
    "Change",
    "Content",
    "DailyPage",
    "DailyPages",
    "FieldDefinition",
    "FieldExistsError",
    "FieldKind",
    "FieldValue",
    "Group",
    "GroupExistsError",
    "GroupKind",
    "GroupNotFoundError",
    "GroupedNote",
    "Inbox",
    "InvalidContentError",
    "InvalidCursorError",
    "InvalidValueError",
    "ListOrder",
    "ListQuery",
    "ListedNote",
    "NewGroup",
    "NewNote",
    "NewNoteType",
    "NoTimeZoneError",
    "NotInInboxError",
    "Note",
    "NoteError",
    "NoteExistsError",
    "NoteGroups",
    "NoteList",
    "NoteNotFoundError",
    "NotePage",
    "NoteProperties",
    "NoteReferences",
    "NoteSaved",
    "NoteTextSearch",
    "NoteType",
    "NoteTypeExistsError",
    "NoteTypeNotFoundError",
    "NoteTypes",
    "Notes",
    "NotesArchive",
    "Paragraph",
    "ParagraphKey",
    "Saved",
    "Sorting",
    "TextMatch",
    "TextQuery",
    "Title",
    "TypeChoice",
    "UnknownBaseError",
    "UnknownFieldError",
    "ValueChanges",
    "Version",
    "VersionIdReusedError",
    "WaitingThought",
    "WrittenDays",
    "read_notes_archive",
]


class Notes:
    """Creates, saves and reads notes.

    Every method takes the owner, and sees only that account's notes.
    """

    def __init__(self, database: Database) -> None:
        self._database = database

    async def create(self, owner: AccountId, new: NewNote) -> Version:
        """Store a new note. Sending the same one again changes nothing."""
        async with self._database.transaction() as session:
            return await create_in(session, owner, new)

    async def save(self, owner: AccountId, change: Change) -> Saved:
        """Add a version. It becomes the latest, and no earlier text is lost."""
        paragraphs = paragraphs_in(change.content)
        async with self._database.transaction() as session:
            if not await repository.lock_note(session, owner, change.note_id):
                raise NoteNotFoundError(change.note_id)
            stored = await repository.version_by_id(session, owner, change.version_id)
            if stored is not None:
                check_same(stored, change, based_on_id=change.based_on_id)
                return await _saved(session, owner, stored)
            row = await _add_change(session, owner, change)
            await repository.update_passages(session, owner, row, paragraphs)
            await announce(session, owner, row)
            return await _saved(session, owner, row)

    async def latest(self, owner: AccountId, note_id: UUID) -> Note:
        async with self._database.transaction() as session:
            row = await repository.latest_version(session, owner, note_id)
            if row is None:
                raise NoteNotFoundError(note_id)
            version = to_version(row)
        return Note(version=version, paragraphs=paragraphs_in(version.content))

    async def version(
        self, owner: AccountId, note_id: UUID, version_id: UUID
    ) -> Version:
        """Any saved text of a note, such as one side of a conflict."""
        async with self._database.transaction() as session:
            row = await repository.version_by_id(session, owner, version_id)
            if row is None or row.object_id != note_id:
                raise NoteNotFoundError(note_id, version_id)
            return to_version(row)


async def _add_change(
    session: AsyncSession, owner: AccountId, change: Change
) -> ObjectVersionRow:
    base = await repository.version_by_id(session, owner, change.based_on_id)
    latest = await repository.latest_version(session, owner, change.note_id)
    if base is None or base.object_id != change.note_id or latest is None:
        raise UnknownBaseError(change.based_on_id)
    row = new_row(change, number=latest.number + 1, based_on_id=base.id)
    await add_version(session, row)
    return row


async def _saved(
    session: AsyncSession, owner: AccountId, row: ObjectVersionRow
) -> Saved:
    """Worked out from what is stored, so a repeated save gets the same answer."""
    before = await repository.version_by_number(
        session, owner, row.object_id, row.number - 1
    )
    conflicts = before is not None and before.id != row.based_on_id
    return Saved(
        version=to_version(row),
        unseen=to_version(before) if before is not None and conflicts else None,
    )
