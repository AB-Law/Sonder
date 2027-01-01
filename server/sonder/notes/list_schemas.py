"""What the list of notes is asked for, and what it answers."""

import base64
import binascii
from datetime import datetime
from enum import StrEnum
from typing import Self
from uuid import UUID

from pydantic import Field

from sonder.notes.schemas import Frozen, NoteError


class ListOrder(StrEnum):
    RECENT = "recent"
    TITLE = "title"


class ListQuery(Frozen):
    order: ListOrder = ListOrder.RECENT
    type_id: UUID | None = None
    # Only notes with no type. `type_id` is then left empty.
    untyped: bool = False
    label_id: UUID | None = None
    collection_id: UUID | None = None
    # Only notes whose name holds these letters, ignoring capitals.
    name: str | None = None
    # Only notes in this world. See worlds.py.
    world_id: UUID | None = None
    # Only these notes, and none of the others. Another module says which.
    only_ids: tuple[UUID, ...] | None = None
    without_ids: tuple[UUID, ...] = ()
    # `next` of the page before this one.
    after: str | None = None
    limit: int = Field(default=50, ge=1, le=100)


class ListedNote(Frozen):
    id: UUID
    # The first paragraph with words, and the one after it. Empty if there is none.
    name: str
    preview: str
    type_name: str | None
    labels: tuple[str, ...]
    edited_at: datetime
    # The names of its spaces, filled in where the list meets the spaces.
    spaces: tuple[str, ...] = ()


class NoteSummary(Frozen):
    """How one note shows in a list kept by another module."""

    type_id: UUID | None
    # The first paragraph with words, and the one after it. Empty if there is none.
    name: str
    preview: str


class NotePage(Frozen):
    notes: tuple[ListedNote, ...]
    # Ask for the notes after these with this. Empty on the last page.
    next: str | None


class InvalidCursorError(NoteError):
    """`after` is not the `next` of a page in this order."""


class Cursor(Frozen):
    """The last note of a page, as it was ordered then.

    It holds the values rather than the note's place, so a note edited between
    two pages does not make the next one start again.
    """

    note_id: UUID
    edited_at: datetime | None = None
    # PostgreSQL cannot compare text holding a zero byte.
    title: str | None = Field(default=None, pattern=r"^[^\x00]*$")

    def encoded(self) -> str:
        return base64.urlsafe_b64encode(self.model_dump_json().encode()).decode()

    @classmethod
    def decoded(cls, words: str) -> Self:
        try:
            return cls.model_validate_json(base64.urlsafe_b64decode(words))
        except (binascii.Error, ValueError) as error:
            raise InvalidCursorError from error
