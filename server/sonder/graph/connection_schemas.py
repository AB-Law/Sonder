"""What goes into and out of the connections of the "Me" page."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sonder.graph.schemas import Frozen
from sonder.notes.service import PrivacyLevel

REASON_LENGTH = 300


class ConnectionState(StrEnum):
    SUGGESTED = "suggested"
    KEPT = "kept"
    REJECTED = "rejected"
    # AI was asked and said no. Never listed.
    NONE = "none"


class ConnectionChoice(StrEnum):
    """What you can say. "suggested" takes a Keep or a Reject back."""

    SUGGESTED = "suggested"
    KEPT = "kept"
    REJECTED = "rejected"


class Side(Frozen):
    """One note of a pair: the paragraph looked at, and the words from it."""

    note_id: UUID
    passage_id: UUID
    # Empty for an answer of "no".
    quote: str = ""


class NewConnection(Frozen):
    """AI's answer about a pair. No reason means it said no."""

    one: Side
    other: Side
    reason: str = ""


class ConnectedNote(Frozen):
    note_id: UUID
    name: str
    passage_id: UUID
    quote: str


class Connection(Frozen):
    """`level` is the stricter of the two paragraphs': the reason is about both."""

    connection_id: UUID
    state: ConnectionState
    reason: str
    level: PrivacyLevel
    found_at: datetime
    notes: tuple[ConnectedNote, ...]


class Lead(Frozen):
    """Two paragraphs that what AI already found puts side by side."""

    here: Side
    there: Side


class ArchivedConnection(Frozen):
    """One row, as an export holds it."""

    id: UUID
    first_note_id: UUID
    second_note_id: UUID
    state: ConnectionState
    reason: str | None
    first_passage_id: UUID
    first_quote: str | None
    second_passage_id: UUID
    second_quote: str | None
    created_at: datetime
    decided_at: datetime | None


class ConnectionNotFoundError(Exception):
    """The owner has no such connection to choose about."""
