"""The data that goes into and out of the graph module, and what can go wrong."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class LinkKind(StrEnum):
    """What the first note has to do with the second."""

    RELATES_TO = "relates_to"
    CAUSES = "causes"
    PART_OF = "part_of"
    CONTRADICTS = "contradicts"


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


class LinkError(Exception):
    """The graph module refused the request. Nothing was changed."""


class LinkNotFoundError(LinkError):
    """There is no such link."""


class LinkedNoteNotFoundError(LinkError):
    """There is no such note."""


class UnknownParagraphError(LinkError):
    """The first note has no such paragraph."""


class LinkIdReusedError(LinkError):
    """This ID already belongs to a different link."""
