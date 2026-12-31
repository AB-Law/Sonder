"""What goes into and out of the views you state about topics."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sonder.graph.schemas import Frozen


class ViewState(StrEnum):
    FOUND = "found"
    # "Not my view". Never listed, and not found again.
    REJECTED = "rejected"


class Topic(Frozen):
    """Something AI found that a note mentions."""

    name: str
    # The other names it goes by, from items merged into it.
    also: tuple[str, ...] = ()
    # The note it is, if the topic is a note of yours.
    note_id: UUID | None = None


class NewView(Frozen):
    topic: Topic
    passage_id: UUID
    quote: str


class StatedView(Frozen):
    view_id: UUID
    note_id: UUID
    passage_id: UUID
    topic_name: str
    topic_note_id: UUID | None
    quote: str


class ArchivedView(Frozen):
    """One row, as an export holds it."""

    id: UUID
    note_id: UUID
    passage_id: UUID
    topic_name: str
    topic_note_id: UUID | None
    quote: str | None
    state: ViewState
    created_at: datetime


class ViewNotFoundError(Exception):
    """The owner has no such view."""
