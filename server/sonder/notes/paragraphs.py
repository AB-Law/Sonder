"""Finds the paragraphs in an editor document.

The document is a tree of nodes. A paragraph, heading or code block is one
paragraph to Sonder, wherever it sits: in a list, a quote or a table. Each
needs its own ID in `attrs.id`, which the editor keeps when the words change.
"""

import re
from collections.abc import Iterator
from uuid import UUID

from pydantic import BaseModel, JsonValue, ValidationError

from sonder.notes.schemas import (
    Content,
    InvalidContentError,
    Paragraph,
    UnstorableTextError,
)

PARAGRAPH_TYPES = frozenset({"paragraph", "heading", "codeBlock"})
# A null, or half of a two-part character. An emoji is one whole character here.
_UNSTORABLE = re.compile("[\x00\ud800-\udfff]")


class Node(BaseModel):
    """The parts of an editor node that matter here."""

    type: str
    attrs: dict[str, JsonValue] | None = None
    text: str | None = None
    content: list["Node"] = []


def paragraphs_in(content: Content) -> tuple[Paragraph, ...]:
    """The paragraphs of a document, in reading order."""
    _check_storable(content)
    try:
        document = Node.model_validate(content)
    except ValidationError as error:
        raise InvalidContentError("This is not an editor document.") from error
    found = tuple(_walk(document))
    if len({paragraph.id for paragraph in found}) != len(found):
        raise InvalidContentError("Two paragraphs have the same ID.")
    return found


def _check_storable(content: Content) -> None:
    """Looks at every string, as all of the document is stored."""
    waiting: list[JsonValue] = [content]
    while waiting:
        value = waiting.pop()
        if isinstance(value, dict):
            waiting.extend(value)
            waiting.extend(value.values())
        elif isinstance(value, list):
            waiting.extend(value)
        elif isinstance(value, str) and _UNSTORABLE.search(value):
            raise UnstorableTextError("A character cannot be stored.")


def _walk(node: Node) -> Iterator[Paragraph]:
    if node.type in PARAGRAPH_TYPES:
        yield Paragraph(id=_id_of(node), text=_text_of(node))
        return
    for child in node.content:
        yield from _walk(child)


def _id_of(node: Node) -> UUID:
    value = (node.attrs or {}).get("id")
    if isinstance(value, str):
        try:
            return UUID(value)
        except ValueError:
            pass
    raise InvalidContentError(f"A {node.type} has no valid ID.")


def _text_of(node: Node) -> str:
    if node.type == "hardBreak":
        return "\n"
    if node.type == "noteLink":
        return _linked_name(node)
    return (node.text or "") + "".join(_text_of(child) for child in node.content)


def _linked_name(node: Node) -> str:
    """A link reads as the name it was made with, so search can find it."""
    name = (node.attrs or {}).get("name")
    return name if isinstance(name, str) else ""
