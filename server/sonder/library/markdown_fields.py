"""Reads the fields at the top of a Markdown file, written in YAML.

A field that cannot be used as it is, such as one of your own, is kept as words.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

import yaml
from pydantic import StrictFloat, StrictInt, StrictStr, TypeAdapter, ValidationError

# Fields start on the line after the first `---`. A blank line there makes it a rule.
_BLOCK = re.compile(r"\A---[ \t]*\n(?![ \t]*\n)(.*?\n)??---[ \t]*(?:\n|\Z)", re.DOTALL)
# Far more than anyone writes, and small enough to read quickly.
_LONGEST = 100_000

FieldValue = StrictStr | StrictInt | StrictFloat


@dataclass(frozen=True)
class Fields:
    id: UUID | None = None
    created: datetime | None = None
    edited: datetime | None = None
    type_name: str | None = None
    values: Mapping[str, FieldValue] | None = None
    tags: tuple[str, ...] = ()
    collections: tuple[str, ...] = ()
    spaces: tuple[str, ...] = ()


_ID = TypeAdapter(UUID)
_WHEN = TypeAdapter(datetime)
_NAME = TypeAdapter(StrictStr)
_VALUES = TypeAdapter(dict[StrictStr, FieldValue])
_NAMES = TypeAdapter(tuple[StrictStr, ...])
_MAPPING = TypeAdapter(dict[StrictStr, object])


def split_fields(markdown: str) -> tuple[Fields, str, str]:
    """The fields, the words of fields that were not used, and the rest.

    If the top of the file is not a list of fields, all of it is the rest.
    """
    found = _BLOCK.match(markdown)
    mapping = _load(found.group(1) or "") if found else None
    if found is None or mapping is None:
        return Fields(), "", markdown
    taken = _Taken(mapping)
    fields = Fields(
        id=taken.read("id", _ID),
        created=taken.read("created", _WHEN),
        edited=taken.read("edited", _WHEN),
        type_name=taken.read("type", _NAME),
        values=taken.read("fields", _VALUES),
        tags=taken.read("tags", _NAMES) or (),
        collections=taken.read("collections", _NAMES) or (),
        spaces=taken.read("spaces", _NAMES) or (),
    )
    return fields, _words(taken.left), markdown[found.end() :]


class _Taken:
    def __init__(self, mapping: Mapping[str, object]) -> None:
        self.left = dict(mapping)

    def read[T](self, key: str, shape: TypeAdapter[T]) -> T | None:
        try:
            value = shape.validate_python(self.left.get(key))
        except ValidationError:
            return None
        del self.left[key]
        return value


def _load(source: str) -> dict[str, object] | None:
    """The fields, read safely: plain values only, and nothing runs."""
    if len(source) > _LONGEST:
        return None
    try:
        # A repeated part (an alias) can make a small file huge once written out.
        if any(isinstance(event, yaml.AliasEvent) for event in _events(source)):
            return None
        return _MAPPING.validate_python(yaml.safe_load(source))
    except (yaml.YAMLError, ValueError, OverflowError, RecursionError):
        return None


def _events(source: str) -> Any:  # noqa: ANN401
    return yaml.parse(source, Loader=yaml.SafeLoader)


def _words(left: Mapping[str, object]) -> str:
    if not left:
        return ""
    return yaml.safe_dump(dict(left), allow_unicode=True, sort_keys=False).strip()
