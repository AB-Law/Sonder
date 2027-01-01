"""The data for spaces, and what can go wrong."""

from datetime import datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from sonder.notes.service import Label
from sonder.spaces.status_schemas import NoteStatus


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


def _each_type_once(blocks: tuple[Block, ...]) -> tuple[Block, ...]:
    if len({block.note_type_id for block in blocks}) != len(blocks):
        raise ValueError("Each note type can have one block.")
    return blocks


class Arrangement(Frozen):
    """The overview blocks of a space, all of them, in the order they show."""

    blocks: Annotated[tuple[Block, ...], AfterValidator(_each_type_once)]


def _storable(text: str) -> str:
    if "\x00" in text:
        raise ValueError("A description cannot hold this character.")
    return text


# What the writer says they are building. AI reads it along with the notes.
Description = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=2000),
    AfterValidator(_storable),
]
MAX_KINDS = 20


class Renaming(Frozen):
    name: Label


class NewSpace(Frozen):
    id: UUID
    name: Label
    template: TemplateName
    # Left out, the template decides.
    keep_separate: bool | None = None
    switches: Switches | None = None
    description: Description = ""
    # Note types of the writer's own, each with a block, after the template's.
    kinds: Annotated[tuple[Label, ...], Field(max_length=MAX_KINDS)] = ()


class Space(Frozen):
    id: UUID
    name: str
    template: TemplateName
    switches: Switches
    blocks: tuple[Block, ...]
    # It has a world of its own. Older exports have no such spaces.
    kept_separate: bool = False
    description: Description = ""


class SpaceNote(Frozen):
    """A note in a space. Its name is empty if nothing is written."""

    id: UUID
    name: str


class BlockNote(Frozen):
    """A note as an overview block lists it."""

    id: UUID
    name: str
    preview: str
    # None while the space's labels are off.
    status: NoteStatus | None = None


class OverviewBlock(Frozen):
    """A block with what is in it now."""

    note_type_id: UUID
    type_name: str
    notes: tuple[BlockNote, ...]


class SharedReason(StrEnum):
    """Why a note cannot go into a separate world yet."""

    OTHER_SPACE = "other_space"
    JOURNAL = "journal"
    LINKED = "linked"


class SharedNote(Frozen):
    id: UUID
    name: str
    reasons: tuple[SharedReason, ...]


class ArchivedSpaceMember(Frozen):
    note_id: UUID
    added_at: datetime
    # Older exports have none.
    status: NoteStatus = NoteStatus.DRAFT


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


class SharedNotesError(SpaceError):
    """These notes are shared with real life or another space. Split them first."""

    def __init__(self, notes: tuple[SharedNote, ...]) -> None:
        super().__init__(notes)
        self.notes = notes


class NoteInAnotherWorldError(SpaceError):
    """The note belongs to the world of another space."""


class NoteStillLinkedError(SpaceError):
    """The note is linked to others in this separate world."""


class SeparateSpaceHasNotesError(SpaceError):
    """A separate space with notes in it cannot be removed."""


class UnknownBlockTypeError(SpaceError):
    """A block lists a note type the owner does not have."""
