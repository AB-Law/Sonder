"""Finds the paragraphs in an editor document.

The document is a tree of nodes. A paragraph, heading or code block is one
paragraph to Sonder, wherever it sits: in a list, a quote or a table. Each
needs its own ID in `attrs.id`, which the editor keeps when the words change.
"""

from collections.abc import Iterator
from uuid import UUID

from pydantic import BaseModel, JsonValue, ValidationError

from sonder.notes.schemas import Content, InvalidContentError, Paragraph

PARAGRAPH_TYPES = frozenset({"paragraph", "heading", "codeBlock"})


class Node(BaseModel):
    """The parts of an editor node that matter here."""

    type: str
    attrs: dict[str, JsonValue] | None = None
    text: str | None = None
    content: list["Node"] = []


def paragraphs_in(content: Content) -> tuple[Paragraph, ...]:
    """The paragraphs of a document, in reading order."""
    try:
        document = Node.model_validate(content)
    except ValidationError as error:
        raise InvalidContentError("This is not an editor document.") from error
    found = tuple(_walk(document))
    if len({paragraph.id for paragraph in found}) != len(found):
        raise InvalidContentError("Two paragraphs have the same ID.")
    return found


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
    return (node.text or "") + "".join(_text_of(child) for child in node.content)
