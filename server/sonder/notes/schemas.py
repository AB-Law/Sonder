"""The data that goes into and out of the notes module, and what can go wrong.

The device chooses every ID, so that a change sent twice is recognised.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, JsonValue

from sonder.accounts.service import AccountId

# The editor's document, with its formatting.
Content = dict[str, JsonValue]

# The name of the job that carries NoteSaved.
NOTE_SAVED_JOB = "notes.note_saved"
# The name of the job that carries NoteDeleted.
NOTE_DELETED_JOB = "notes.note_deleted"


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class NewNote(Frozen):
    note_id: UUID
    version_id: UUID
    content: Content


class Change(Frozen):
    """A new text for a note, and the version it was edited from."""

    note_id: UUID
    version_id: UUID
    based_on_id: UUID
    content: Content


class Paragraph(Frozen):
    id: UUID
    text: str


class Version(Frozen):
    """One saved text of a note."""

    id: UUID
    note_id: UUID
    number: int
    based_on_id: UUID | None
    content: Content
    created_at: datetime


class VersionSummary(Frozen):
    """When one version was saved, without its text."""

    id: UUID
    number: int
    based_on_id: UUID | None
    created_at: datetime


class Restore(Frozen):
    """Bring back the text of `from_id`, as a new version after `based_on_id`."""

    note_id: UUID
    from_id: UUID
    version_id: UUID
    based_on_id: UUID


class Saved(Frozen):
    """What a save stored.

    `unseen` is the text that was the latest when this one arrived, if this one
    was not edited from it. The two conflict, and both are kept.
    """

    version: Version
    unseen: Version | None


class Note(Frozen):
    """A note as it reads now."""

    version: Version
    paragraphs: tuple[Paragraph, ...]


class NoteDeleted(Frozen):
    """A note was deleted for good. Nothing of its text goes with this."""

    owner_id: AccountId
    note_id: UUID


class NoteSaved(Frozen):
    """A note has a new text. Later work, such as AI reading, starts from this."""

    owner_id: AccountId
    note_id: UUID
    version_id: UUID


class NoteError(Exception):
    """The notes module refused the request. Nothing was changed."""


class NoteNotFoundError(NoteError):
    """There is no such note, or no such version of it."""


class NoteExistsError(NoteError):
    """A different note already has this ID."""


class VersionIdReusedError(NoteError):
    """This version ID was already used for a different change."""


class UnknownBaseError(NoteError):
    """The change names a starting version that this note does not have."""


class InvalidContentError(NoteError):
    """The document is not one whose paragraphs can be told apart."""


class UnstorableTextError(InvalidContentError):
    """The document holds a character the database cannot store."""
