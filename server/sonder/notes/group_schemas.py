"""The data for tags and collections, and what can go wrong.

Both are a named group of notes, so they share everything but their kind.
"""

from enum import StrEnum
from uuid import UUID

from sonder.notes.schemas import Frozen, NoteError
from sonder.notes.type_schemas import Label


class GroupKind(StrEnum):
    TAG = "tag"
    COLLECTION = "collection"


class NewGroup(Frozen):
    id: UUID
    name: Label


class Group(Frozen):
    """A tag or a collection."""

    id: UUID
    name: str


class GroupedNote(Frozen):
    """A note in a group. Its name is empty if nothing is written."""

    id: UUID
    name: str


class GroupNotFoundError(NoteError):
    """There is no such tag or collection."""


class GroupExistsError(NoteError):
    """A different one already has this ID or name."""
