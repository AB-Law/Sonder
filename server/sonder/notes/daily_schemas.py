"""The journal page of a day, and what can go wrong."""

from datetime import date

from sonder.notes.schemas import Frozen, Note, NoteError


class DailyPage(Frozen):
    """The page of one day, as it reads now."""

    day: date
    note: Note


class NoTimeZoneError(NoteError):
    """No time zone is saved, so there is no telling which day it is."""
