"""The data for timeline events."""

import datetime as dt
from enum import StrEnum
from typing import Annotated, Self
from uuid import UUID

from pydantic import AfterValidator, StringConstraints, model_validator

from sonder.notes.service import Label
from sonder.spaces.schemas import ArchivedSpace, Frozen, SpaceError, SpaceNote


def _real_date(text: str) -> str:
    parts = [int(part) for part in text.split("-")]
    year, month, day = (*parts, 1, 1)[:3]
    dt.date(year, month, day)  # Raises for the 30th of February.
    return text


# A year, a month or a day, as much as is known: 1912, 1912-10 or 1912-10-14.
# In this shape, sorting the text sorts the dates.
EventDate = Annotated[
    str,
    StringConstraints(pattern=r"^[0-9]{4}(-[0-9]{2}(-[0-9]{2})?)?$"),
    AfterValidator(_real_date),
]


class Side(StrEnum):
    BEFORE = "before"
    AFTER = "after"


class Placement(Frozen):
    """Where an event with no date sits."""

    side: Side
    anchor_id: UUID
    # How the person says when, such as "the winter after the coup".
    words: Label | None = None


class EventDetails(Frozen):
    """What a person says about an event: a date or a place, never both."""

    name: Label
    date: EventDate | None = None
    placement: Placement | None = None
    note_id: UUID | None = None

    @model_validator(mode="after")
    def _date_or_placement(self) -> Self:
        if (self.date is None) == (self.placement is None):
            raise ValueError("Give a date, or place it by another event.")
        return self


class StoredEvent(EventDetails):
    """An event as it is kept, and as an export holds it.

    The field names are part of the export format. Change them with its version.
    """

    id: UUID
    created_at: dt.datetime


class ArchivedTimelineSpace(ArchivedSpace):
    """A space as an export holds it, with its timeline."""

    # Older exports have none.
    events: tuple[StoredEvent, ...] = ()


class TimelineEvent(Frozen):
    """An event as the timeline lists it."""

    id: UUID
    name: str
    date: str | None
    placement: Placement | None
    note: SpaceNote | None


class EventNotFoundError(SpaceError):
    """There is no such event on this timeline."""


class CircularOrderError(SpaceError):
    """The events would be placed by way of each other, in a circle."""


class EventPlacesOthersError(SpaceError):
    """Other events are placed by this one."""


class NoteNotInSpaceError(SpaceError):
    """An event can only name a note that is in the space."""
