"""The data for choosing between two versions of a note."""

from uuid import UUID

from sonder.notes.schemas import Frozen, NoteError, Version


class Conflict(Frozen):
    """The text the note reads as now, and one that was not written into it."""

    latest: Version
    other: Version


class Choice(Frozen):
    """Which of the two to keep. `keep_id` is `latest_id` or `other_id`."""

    note_id: UUID
    latest_id: UUID
    other_id: UUID
    keep_id: UUID
    # Used only to keep the other text, which is saved again as the newest.
    version_id: UUID


class ConflictChangedError(NoteError):
    """The note has changed since the two versions were read."""
