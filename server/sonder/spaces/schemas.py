"""The data for spaces, and what can go wrong."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from sonder.notes.service import Label


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class TemplateName(StrEnum):
    """The built-in templates. Each has a file in template_files."""

    STORY = "story"
    RESEARCH = "research"
    BLANK = "blank"


class Switches(Frozen):
    """The extras a space shows. Both are off until switched on."""

    status: bool = False
    timeline: bool = False


class Block(Frozen):
    """An overview block: a list of the space's notes of one type."""

    note_type_id: UUID


class NewSpace(Frozen):
    id: UUID
    name: Label
    template: TemplateName


class Space(Frozen):
    id: UUID
    name: str
    template: TemplateName
    switches: Switches
    blocks: tuple[Block, ...]


class SpaceNote(Frozen):
    """A note in a space. Its name is empty if nothing is written."""

    id: UUID
    name: str


class ArchivedSpaceMember(Frozen):
    note_id: UUID
    added_at: datetime


class ArchivedSpace(Space):
    """A space as an export holds it, with the notes in it.

    The field names are part of the export format. Change them with its version.
    """

    created_at: datetime
    members: tuple[ArchivedSpaceMember, ...]


class SpaceError(Exception):
    """A change to spaces was refused. Nothing was changed."""


class SpaceNotFoundError(SpaceError):
    """There is no such space."""


class SpaceExistsError(SpaceError):
    """A different space already has this ID."""


class UnknownBlockTypeError(SpaceError):
    """A block lists a note type the owner does not have."""
