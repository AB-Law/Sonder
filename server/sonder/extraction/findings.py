"""What reading a note finds, and why a reading can be thrown away."""

from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from sonder.graph.service import LinkKind


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class ItemType(StrEnum):
    PERSON = "person"
    PLACE = "place"
    IDEA = "idea"


class FoundItem(Frozen):
    """A person, place or idea, and the words of the note that show it."""

    type: ItemType
    name: str
    quote: str
    paragraph_id: UUID


class FoundLink(Frozen):
    """What one found item has to do with another, both by name."""

    source: str
    kind: LinkKind
    target: str
    quote: str
    paragraph_id: UUID


class Findings(Frozen):
    """What one version of a note holds. Nothing here is stored yet."""

    note_id: UUID
    version_id: UUID
    items: tuple[FoundItem, ...] = ()
    links: tuple[FoundLink, ...] = ()


class NoteChangedError(Exception):
    """The note was saved while it was read, so the reading is thrown away."""

    def __init__(self) -> None:
        super().__init__("The note changed while it was being read.")
