"""What matching a note's findings gives."""

from uuid import UUID

from sonder.extraction.findings import Frozen, ItemType
from sonder.graph.service import NoteFindings


class Suggestion(Frozen):
    """A match AI is not sure of, for you to decide. It names a note or an item."""

    type: ItemType
    name: str
    paragraph_id: UUID
    note_id: UUID | None = None
    entity_id: UUID | None = None


class Matches(Frozen):
    """`found` is ready to store. Suggestions join nothing until you approve."""

    found: NoteFindings
    suggestions: tuple[Suggestion, ...] = ()
