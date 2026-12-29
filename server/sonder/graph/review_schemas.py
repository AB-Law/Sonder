"""What the review queue shows: each question, what was answered, what can merge."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sonder.graph.found_schemas import FoundKind
from sonder.graph.schemas import Frozen


class About(StrEnum):
    """What a question asks to join: two found items, or a name and your note."""

    ITEMS = "items"
    NOTE = "note"


class CardSide(Frozen):
    """One of the two things compared, with a sentence and where it is from."""

    name: str
    # How many notes mention it. Empty for one sentence, or one of your notes.
    notes: int | None = None
    quote: str
    note_id: UUID
    note_name: str


class Card(Frozen):
    """One question. `first` keeps its name if you just approve.

    For items, `first` is what you had and `second` the newer name. For a note,
    `first` is the sentence and `second` your note.
    """

    suggestion_id: UUID
    about: About
    kind: FoundKind
    world_id: UUID
    # A sentence shown is one that no cloud AI may read.
    private: bool
    # Why AI asks, where that is known.
    reason: str | None = None
    first: CardSide
    second: CardSide
    # All the mentions the two have between them. Empty for a note.
    mentions: int | None = None


class Outcome(StrEnum):
    MERGED = "merged"
    NOT_SAME = "not_same"
    LINKED = "linked"
    NOT_NOTE = "not_note"
    MERGED_BY_HAND = "merged_by_hand"


class Decided(Frozen):
    """Something you decided. `id` is the question's, or the merged item's."""

    id: UUID
    outcome: Outcome
    name: str
    other_name: str
    decided_at: datetime


class Mergeable(Frozen):
    """A found item that can be merged by hand with another of its kind and world."""

    entity_id: UUID
    kind: FoundKind
    name: str
    world_id: UUID
    notes: int


class Picked(Frozen):
    """The answer that links a note other than the one asked about."""

    picked_id: UUID
    # False if that note was already a question of its own.
    created: bool
