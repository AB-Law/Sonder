"""The data that goes into and out of the graph module, and what can go wrong."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

# How far from the middle of a map a box can be put, either way.
FARTHEST = 100_000


class LinkKind(StrEnum):
    """What the first note has to do with the second."""

    RELATES_TO = "relates_to"
    CAUSES = "causes"
    PART_OF = "part_of"
    CONTRADICTS = "contradicts"
    # The one kind that can join two worlds, such as a character and the real
    # person it is drawn from.
    BASED_ON = "based_on"


class Origin(StrEnum):
    YOU = "you"
    AI = "ai"


class ReviewState(StrEnum):
    SUGGESTED = "suggested"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class NewLink(Frozen):
    """A link you make. The device chooses its ID."""

    link_id: UUID
    from_note_id: UUID
    to_note_id: UUID
    kind: LinkKind = LinkKind.RELATES_TO
    # The paragraph of the first note that holds the link, if it is in the text.
    passage_id: UUID | None = None


class Link(Frozen):
    id: UUID
    from_note_id: UUID
    to_note_id: UUID
    kind: LinkKind
    passage_id: UUID | None
    origin: Origin
    review_state: ReviewState
    created_at: datetime


class OutgoingLink(Frozen):
    """A link from a note. `target_name` is null once the target is removed."""

    link: Link
    target_name: str | None


class Backlink(Frozen):
    """A link to a note, as that note sees it."""

    link: Link
    source_name: str
    # The paragraph that holds the link, if it is still in the source's text.
    passage_text: str | None
    source_is_journal: bool
    source_edited_at: datetime


class Place(Frozen):
    """A spot on a map. The middle is 0, 0; x goes right and y goes down."""

    x: float = Field(ge=-FARTHEST, le=FARTHEST, allow_inf_nan=False)
    y: float = Field(ge=-FARTHEST, le=FARTHEST, allow_inf_nan=False)


class BoxPosition(Place):
    """Where one note's box is on a map."""

    note_id: UUID


class MapPosition(BoxPosition):
    """Where a box is, and on which note's map."""

    map_note_id: UUID


class GraphArchive(Frozen):
    """Everything the graph keeps for one owner. Its names are part of an export."""

    # Also the links that are only suggested, or were rejected.
    links: tuple[Link, ...]
    map_positions: tuple[MapPosition, ...]


class LinkError(Exception):
    """The graph module refused the request. Nothing was changed."""


class LinkNotFoundError(LinkError):
    """There is no such link."""


class LinkedNoteNotFoundError(LinkError):
    """There is no such note."""


class UnknownParagraphError(LinkError):
    """The first note has no such paragraph."""


class LinkAcrossWorldsError(LinkError):
    """The notes are in different worlds, and the kind is not "based on"."""


class LinkIdReusedError(LinkError):
    """This ID already belongs to a different link."""
