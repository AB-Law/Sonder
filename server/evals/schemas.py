"""The sample notes, the expected answers and a model's answers."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from sonder.extraction.service import ItemType
from sonder.graph.service import LinkKind


class Strict(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class NoteKind(StrEnum):
    JOURNAL = "journal"
    IDEA = "idea"
    STORY = "story"
    BOOK = "book"


class ExpectedItem(Strict):
    """Something a good reader finds in a note."""

    # The same in every note that means the same person, place or idea.
    who: str
    type: ItemType
    name: str
    # Other names that are just as right.
    also: tuple[str, ...] = ()


class Link(Strict):
    """What one item in a note has to do with another, both by name."""

    source: str
    kind: LinkKind
    target: str


class Note(Strict):
    id: str
    kind: NoteKind
    text: str
    items: tuple[ExpectedItem, ...] = ()
    links: tuple[Link, ...] = ()


class SampleSet(Strict):
    notes: tuple[Note, ...]
    # Pairs of note IDs that a good reader would connect.
    related: tuple[tuple[str, str], ...]
    # For each note ID, what is right to suggest but no fault to miss.
    fine: dict[str, tuple[ExpectedItem, ...]] = {}
    # Sorts of item this set does not mark, so suggesting one is no fault.
    unmarked: frozenset[ItemType] = frozenset()
    # False if there are right links and related pairs it does not list.
    complete: bool = True
    searches: tuple["SearchCase", ...] = ()


class SearchCase(Strict):
    """Words to search for, and the note that should be found."""

    words: str
    finds: str


class FoundItem(Strict):
    type: ItemType
    name: str
    # The model's own label. Two items with one label are merged into one.
    entity: str


class NoteAnswer(Strict):
    note_id: str
    items: tuple[FoundItem, ...] = ()
    links: tuple[Link, ...] = ()


class Answers(Strict):
    """Everything a model suggested for the sample notes."""

    notes: tuple[NoteAnswer, ...] = ()
    # None when related notes were not looked for.
    related: tuple[tuple[str, str], ...] | None = None
