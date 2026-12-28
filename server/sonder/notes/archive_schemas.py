"""Everything the notes module keeps for one owner, as an export holds it.

The field names are part of the export format. Change them with its version.
"""

from datetime import date, datetime
from uuid import UUID

from pydantic import JsonValue

from sonder.notes.privacy_schemas import PrivacySetting
from sonder.notes.schemas import Content, Frozen
from sonder.notes.type_schemas import NoteType


class ArchivedVersion(Frozen):
    id: UUID
    number: int
    based_on_id: UUID | None
    content: Content
    created_at: datetime


class ArchivedPassage(Frozen):
    """A paragraph. Its position is empty once it is removed from the text."""

    id: UUID
    position: int | None
    text: str
    changed_in_id: UUID


class ArchivedValue(Frozen):
    field_id: UUID
    value: JsonValue


class ArchivedNote(Frozen):
    id: UUID
    world_id: UUID
    type_id: UUID | None
    created_at: datetime
    field_values: tuple[ArchivedValue, ...]
    versions: tuple[ArchivedVersion, ...]
    passages: tuple[ArchivedPassage, ...]
    # Versions chosen about, so they are not asked about again. Older exports
    # have none.
    settled: tuple[UUID, ...] = ()
    # Older exports have none, which is the default.
    privacy: PrivacySetting = PrivacySetting.DEFAULT


class ArchivedMember(Frozen):
    note_id: UUID
    added_at: datetime


class ArchivedGroup(Frozen):
    """A tag or a collection, with the notes in it."""

    id: UUID
    name: str
    members: tuple[ArchivedMember, ...]


class ArchivedDailyPage(Frozen):
    day: date
    note_id: UUID


class NotesArchive(Frozen):
    types: tuple[NoteType, ...]
    notes: tuple[ArchivedNote, ...]
    tags: tuple[ArchivedGroup, ...]
    collections: tuple[ArchivedGroup, ...]
    daily_pages: tuple[ArchivedDailyPage, ...]
    # The notes that are still in the Inbox.
    inbox: tuple[UUID, ...]
