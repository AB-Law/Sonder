from uuid import uuid4

import pytest
from pydantic import ValidationError

from sonder.notes.field_values import check_value
from sonder.notes.service import (
    FieldDefinition,
    FieldKind,
    FieldValue,
    InvalidValueError,
    ValueChanges,
)


def field(kind: FieldKind) -> FieldDefinition:
    choices = ("Reading", "Finished") if kind is FieldKind.CHOICE else ()
    return FieldDefinition(id=uuid4(), name="Field", kind=kind, choices=choices)


@pytest.mark.parametrize(
    ("kind", "value"),
    [
        (FieldKind.TEXT, "Kalki"),
        (FieldKind.NUMBER, 7),
        (FieldKind.NUMBER, 4.5),
        (FieldKind.DATE, "2028-02-29"),
        (FieldKind.CHOICE, "Finished"),
    ],
)
def test_a_fitting_value_is_accepted(kind: FieldKind, value: FieldValue) -> None:
    check_value(field(kind), value)


@pytest.mark.parametrize(
    ("kind", "value"),
    [
        (FieldKind.TEXT, 7),
        (FieldKind.NUMBER, "7"),
        (FieldKind.DATE, "2027-02-29"),
        (FieldKind.DATE, "20270131"),
        (FieldKind.DATE, "tomorrow"),
        (FieldKind.DATE, 2027),
        (FieldKind.CHOICE, "finished"),
        (FieldKind.CHOICE, 1),
    ],
)
def test_a_wrong_value_is_refused(kind: FieldKind, value: FieldValue) -> None:
    with pytest.raises(InvalidValueError):
        check_value(field(kind), value)


@pytest.mark.parametrize("value", [True, float("nan"), float("inf"), "a\x00b", [1]])
def test_a_value_that_cannot_be_stored_is_refused(value: object) -> None:
    with pytest.raises(ValidationError):
        ValueChanges.model_validate({"values": {uuid4(): value}})


@pytest.mark.parametrize(
    ("kind", "choices"),
    [("choice", []), ("choice", ["A", "A"]), ("text", ["A"])],
)
def test_only_a_choice_field_has_choices(kind: str, choices: list[str]) -> None:
    with pytest.raises(ValidationError):
        FieldDefinition.model_validate(
            {"id": uuid4(), "name": "Field", "kind": kind, "choices": choices}
        )
