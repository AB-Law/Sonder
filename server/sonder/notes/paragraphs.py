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


# The notes a paragraph links to. None is a link that names no note.
LinkedNotes = frozenset[UUID | None]


class Node(BaseModel):
    """The parts of an editor node that matter here."""

    type: str
    attrs: dict[str, JsonValue] | None = None
    text: str | None = None
    content: list["Node"] = []


def paragraphs_in(content: Content) -> tuple[Paragraph, ...]:
    """The paragraphs of a document, in reading order."""
    _check_storable(content)
    found = tuple(
        Paragraph(id=_id_of(node), text=_text_of(node))
        for node in _walk(_document(content))
    )
    if len({paragraph.id for paragraph in found}) != len(found):
        raise InvalidContentError("Two paragraphs have the same ID.")
    return found


def linked_notes(content: Content) -> dict[UUID, LinkedNotes]:
    """The notes each paragraph of a stored document links to."""
    return {_id_of(node): _links_in(node) for node in _walk(_document(content))}


def name_links(content: Content) -> LinkedNotes:
    """The links in the first paragraph with words, which names the note."""
    for node in _walk(_document(content)):
        if _text_of(node).strip():
            return _links_in(node)
    return frozenset()


def _document(content: Content) -> Node:
    try:
        return Node.model_validate(content)
    except ValidationError as error:
        raise InvalidContentError("This is not an editor document.") from error


def _links_in(node: Node) -> LinkedNotes:
    if node.type == "noteLink":
        return frozenset({_uuid_in(node, "noteId")})
    return frozenset[UUID | None]().union(*map(_links_in, node.content))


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


def _walk(node: Node) -> Iterator[Node]:
    """The nodes that are one paragraph each, in reading order."""
    if node.type in PARAGRAPH_TYPES:
        yield node
        return
    for child in node.content:
        yield from _walk(child)


def _id_of(node: Node) -> UUID:
    found = _uuid_in(node, "id")
    if found is None:
        raise InvalidContentError(f"A {node.type} has no valid ID.")
    return found


def _uuid_in(node: Node, attribute: str) -> UUID | None:
    value = (node.attrs or {}).get(attribute)
    if isinstance(value, str):
        try:
            return UUID(value)
        except ValueError:
            pass
    return None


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
