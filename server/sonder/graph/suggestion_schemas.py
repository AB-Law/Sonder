"""The matches AI was not sure of, and what can go wrong answering or merging."""

from enum import StrEnum
from uuid import UUID

from sonder.graph.found_schemas import FindingsError, FoundKind
from sonder.graph.schemas import Frozen


class SuggestionState(StrEnum):
    OPEN = "open"
    APPROVED = "approved"
    REJECTED = "rejected"


class Question(Frozen):
    """One suggestion still to be answered. It joins nothing until you say yes."""

    suggestion_id: UUID
    note_id: UUID
    passage_id: UUID
    kind: FoundKind
    name: str
    quote: str
    target_note_id: UUID | None
    target_entity_id: UUID | None
    target_name: str
    # Why AI asks. None if nothing was saved, or its paragraphs have changed.
    reason: str | None = None


class SuggestionNotFoundError(FindingsError):
    """There is no such question, or it can no longer be answered."""


class EntityNotFoundError(FindingsError):
    """There is no such found item."""


class CannotMergeError(FindingsError):
    """They are of two kinds, or already one."""


class CannotSplitError(FindingsError):
    """It was not merged, or the notes named are not all, and only, some of its."""
