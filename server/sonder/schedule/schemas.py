"""The data that goes into and out of the schedule, and what can go wrong."""

from datetime import date, datetime, time
from typing import Annotated, Self
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    model_validator,
)

Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class EntryDetails(Frozen):
    """What you choose for an entry. With no times it lasts all day."""

    day: date
    starts: time | None = None
    ends: time | None = None
    title: Title

    @model_validator(mode="after")
    def _whole_times(self) -> Self:
        if (self.starts is None) != (self.ends is None):
            raise ValueError("give both times, or neither")
        if self.starts is not None and self.ends is not None:
            if self.starts.tzinfo or self.ends.tzinfo:
                raise ValueError("times have no time zone")
            if self.ends <= self.starts:
                raise ValueError("it must end after it starts")
        return self


class Entry(EntryDetails):
    id: UUID


class Schedule(Frozen):
    """Whether the schedule is turned on, and the entries of some days."""

    shown: bool
    entries: tuple[Entry, ...]


class ShownChoice(Frozen):
    shown: bool


class ArchivedEntry(Entry):
    """An entry as an export holds it. The names are part of the format."""

    created_at: datetime


class EntryNotFoundError(Exception):
    """You have no entry with that ID."""


class EntryIdTakenError(Exception):
    """The ID is already used. Nothing was stored."""
