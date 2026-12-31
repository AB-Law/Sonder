"""What goes into and out of the store of possible contradictions."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sonder.graph.schemas import Frozen
from sonder.notes.service import PrivacyLevel

REASON_LENGTH = 300


class ContradictionState(StrEnum):
    OPEN = "open"
    DISMISSED = "dismissed"


class Line(Frozen):
    """Words in one paragraph of one note."""

    note_id: UUID
    passage_id: UUID
    quote: str


class NewContradiction(Frozen):
    """One AI found. `here` is in the note that was checked."""

    here: Line
    there: Line
    reason: str


class Contradiction(Frozen):
    """One to show on a note: `here` is in that note."""

    contradiction_id: UUID
    reason: str
    here: Line
    there: Line
    # The stricter of the two paragraphs.
    level: PrivacyLevel


class ArchivedContradiction(Frozen):
    """A row as an export holds it. Its names are part of the export format."""

    id: UUID
    note_id: UUID
    passage_id: UUID
    quote: str | None
    other_note_id: UUID
    other_passage_id: UUID
    other_quote: str | None
    reason: str
    state: ContradictionState
    created_at: datetime


class ContradictionNotFoundError(Exception):
    """No such possible contradiction of this owner."""
