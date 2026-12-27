"""The rule for which values each kind of field accepts."""

import re
from datetime import date

from sonder.notes.type_schemas import (
    FieldDefinition,
    FieldKind,
    FieldValue,
    InvalidValueError,
)

# date.fromisoformat also reads forms such as "20260131", which are not wanted.
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)


def check_value(field: FieldDefinition, value: FieldValue) -> None:
    """Raise InvalidValueError if the field cannot hold the value."""
    if not _suits(field, value):
        # Only the field is named: the value is private writing.
        raise InvalidValueError(field.id)


def _suits(field: FieldDefinition, value: FieldValue) -> bool:
    match field.kind:
        case FieldKind.TEXT:
            return isinstance(value, str)
        case FieldKind.NUMBER:
            return isinstance(value, int | float)
        case FieldKind.DATE:
            return isinstance(value, str) and _is_date(value)
        case FieldKind.CHOICE:
            return value in field.choices


def _is_date(value: str) -> bool:
    if not _DATE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True
