"""The data that goes into and out of the Inbox, and what can go wrong."""

from datetime import datetime
from uuid import UUID

from pydantic import Field

from sonder.notes.schemas import Frozen, NoteError
from sonder.notes.type_schemas import Text

MAX_TITLE_LENGTH = 200
MAX_LABELS = 50


class WaitingThought(Frozen):
    """A thought that is not sorted yet, with all of its words."""

    note_id: UUID
    words: str
    captured_at: datetime


class Title(Frozen):
    """A heading to put above the captured words. The device chooses the IDs."""

    words: Text = Field(min_length=1, max_length=MAX_TITLE_LENGTH)
    version_id: UUID
    paragraph_id: UUID


class Sorting(Frozen):
    """What to give a thought as it leaves the Inbox. All of it is optional."""

    title: Title | None = None
    type_id: UUID | None = None
    collection_id: UUID | None = None
    label_ids: tuple[UUID, ...] = Field(default=(), max_length=MAX_LABELS)


class NotInInboxError(NoteError):
    """The note is not waiting in the Inbox."""
