"""The data for note types and field values, and what can go wrong."""

from collections.abc import Hashable, Iterable
from enum import StrEnum
from typing import Annotated, Self
from uuid import UUID

from pydantic import AfterValidator, Field, StringConstraints, model_validator

from sonder.notes.schemas import Frozen, NoteError

MAX_FIELDS = 100
MAX_CHOICES = 100
MAX_TEXT_LENGTH = 10_000


def _storable(text: str) -> str:
    # The database cannot store this character.
    if "\x00" in text:
        raise ValueError("The text contains a null character.")
    return text


Label = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
    AfterValidator(_storable),
]
Text = Annotated[
    str,
    Field(strict=True, max_length=MAX_TEXT_LENGTH),
    AfterValidator(_storable),
]
# Strict, so that "7" is not quietly read as the number 7, or true as 1.
Number = (
    Annotated[int, Field(strict=True)]
    | Annotated[float, Field(strict=True, allow_inf_nan=False)]
)
# Dates travel as text, such as "2026-01-31".
FieldValue = Text | Number


class FieldKind(StrEnum):
    TEXT = "text"
    NUMBER = "number"
    DATE = "date"
    CHOICE = "choice"


def _all_different(items: Iterable[Hashable]) -> bool:
    seen = list(items)
    return len(set(seen)) == len(seen)


class FieldDefinition(Frozen):
    id: UUID
    name: Label
    kind: FieldKind
    choices: tuple[Label, ...] = Field(default=(), max_length=MAX_CHOICES)

    @model_validator(mode="after")
    def only_a_choice_field_has_choices(self) -> Self:
        if (self.kind is FieldKind.CHOICE) != bool(self.choices):
            raise ValueError("A choice field needs choices, and no other has any.")
        if not _all_different(self.choices):
            raise ValueError("Each choice must be different.")
        return self


class TypeRenaming(Frozen):
    name: Label


class NewNoteType(Frozen):
    type_id: UUID
    name: Label
    fields: tuple[FieldDefinition, ...] = Field(default=(), max_length=MAX_FIELDS)

    @model_validator(mode="after")
    def fields_are_different(self) -> Self:
        ids = _all_different(field.id for field in self.fields)
        if not (ids and _all_different(field.name for field in self.fields)):
            raise ValueError("Each field needs its own ID and name.")
        return self


class NoteType(Frozen):
    id: UUID
    name: str
    fields: tuple[FieldDefinition, ...]


class TypeChoice(Frozen):
    """The type to give a note. None makes it a plain note."""

    type_id: UUID | None


class ValueChanges(Frozen):
    """New values by field ID. None empties a field. Other fields stay."""

    values: dict[UUID, FieldValue | None] = Field(max_length=MAX_FIELDS)


class NoteProperties(Frozen):
    """A note's type, and the values of that type's fields."""

    note_id: UUID
    type_id: UUID | None
    values: dict[UUID, FieldValue]


class NoteTypeNotFoundError(NoteError):
    """There is no such type."""


class NoteTypeExistsError(NoteError):
    """A different type already has this ID or name."""


class FieldExistsError(NoteError):
    """A different field already has this ID, or the type has one of this name."""


class UnknownFieldError(NoteError):
    """The note's type has no such field."""


class InvalidValueError(NoteError):
    """The value does not suit the field's kind."""
