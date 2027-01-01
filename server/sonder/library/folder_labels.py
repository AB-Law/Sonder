"""What a file's fields at the top say about its note: tags, type and fields.

What cannot be used as a name stays in the note as words.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field

from pydantic import TypeAdapter, ValidationError

from sonder.library.markdown_fields import Fields, FieldValue
from sonder.notes.service import Label

_LABEL = TypeAdapter(Label)


@dataclass(frozen=True)
class Labels:
    tags: tuple[str, ...] = ()
    collections: tuple[str, ...] = ()
    type_name: str | None = None
    values: dict[str, FieldValue] = field(default_factory=dict[str, FieldValue])


def labels_of(
    fields: Fields, written_tags: tuple[str, ...] = ()
) -> tuple[Labels, list[str]]:
    """What can be given to the note, and the lines that have to stay as words.

    `written_tags` are words of the note already, so none of them is repeated.
    """
    tags, bad_tags = _split(fields.tags)
    written, _ = _split(written_tags)
    tags = tuple(dict.fromkeys((*tags, *written)))
    collections, bad_collections = _split(fields.collections)
    type_name = _name(fields.type_name) if fields.type_name is not None else None
    values: dict[str, FieldValue] = {}
    left: list[str] = []
    for name, value in (fields.values or {}).items():
        usable = _name(name)
        # A field belongs to a type, so without one it has nowhere to go.
        if type_name is None or usable is None:
            left.append(f"{name}: {value}")
        else:
            values[usable] = value
    if fields.type_name is not None and type_name is None:
        left.insert(0, f"type: {fields.type_name}")
    left += [f"tag: {name}" for name in bad_tags]
    left += [f"collection: {name}" for name in bad_collections]
    return Labels(tags, collections, type_name, values), left


def _name(written: str) -> str | None:
    if "\x00" in written:
        return None
    try:
        return _LABEL.validate_python(written)
    except ValidationError:
        return None


def _split(written: Iterable[str]) -> tuple[tuple[str, ...], list[str]]:
    usable: list[str] = []
    others: list[str] = []
    for name in written:
        found = _name(name)
        if found is None:
            others.append(name)
        else:
            usable.append(found)
    return tuple(dict.fromkeys(usable)), others
