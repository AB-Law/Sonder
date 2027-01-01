"""What the Home page shows."""

from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class Today(Frozen):
    day: date
    # Whether the day's journal page has writing, and its first line if so.
    written: bool
    first_line: str


class RecentWork(Frozen):
    note_id: UUID
    name: str
    # A line of its writing. A journal page is named by its day, so this is its first.
    preview: str
    type_name: str | None
    space_name: str | None
    # The day it is the journal page of. Empty for any other note.
    journal_day: date | None
    edited_at: datetime


class UnfinishedKind(StrEnum):
    INBOX = "inbox"
    DRAFT = "draft"


class UnfinishedIdea(Frozen):
    note_id: UUID
    name: str
    kind: UnfinishedKind
    # The space it is a draft in. Empty for an Inbox thought.
    space_name: str | None
    # When it was captured (Inbox) or last edited (draft).
    since: datetime


class UnfinishedPage(Frozen):
    ideas: tuple[UnfinishedIdea, ...]
    # Whether there are others after these.
    more: bool


class HomePage(Frozen):
    today: Today
    recent: tuple[RecentWork, ...]
    unfinished: UnfinishedPage
