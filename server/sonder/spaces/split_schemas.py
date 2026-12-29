"""What is chosen for each shared note when a space is split off."""

from collections.abc import Mapping
from enum import StrEnum
from uuid import UUID

from pydantic import Field

from sonder.spaces.schemas import Frozen


class SplitChoice(StrEnum):
    #: A new note with the same text takes its place in the space.
    COPY = "copy"
    #: It leaves the space and stays where else it is.
    TAKE_OUT = "take_out"


class Split(Frozen):
    """A choice for each shared note, by its ID. Others stay as they are."""

    choices: Mapping[UUID, SplitChoice] = Field(
        default_factory=dict[UUID, SplitChoice], max_length=10_000
    )
