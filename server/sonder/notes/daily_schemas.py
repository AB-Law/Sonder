"""The journal page of a day, and what can go wrong."""

from datetime import date

from sonder.notes.schemas import Frozen, Note, NoteError


class DailyPage(Frozen):
    """The page of one day, as it reads now."""

    day: date
    note: Note


class WrittenDays(Frozen):
    """The days in a range whose page has writing."""

    days: tuple[date, ...]


class DayPreview(Frozen):
    """A written day and the start of its words."""

    day: date
    line: str


class DayPreviews(Frozen):
    days: tuple[DayPreview, ...]


class NoTimeZoneError(NoteError):
    """No time zone is saved, so there is no telling which day it is."""
