"""Builds the parts of an editor document.

The editor is set up in web/src/screens/note/extensions.ts. It will not open a
note that holds anything else, so add a kind of node here only if it is there.
"""

from collections.abc import Sequence
from uuid import uuid4

from pydantic import JsonValue

EditorNode = dict[str, JsonValue]
Marks = tuple[EditorNode, ...]

PICTURE = "noteImage"
NOTE_LINK = "noteLink"


def node(
    kind: str, content: Sequence[EditorNode] = (), **attrs: JsonValue
) -> EditorNode:
    made: EditorNode = {"type": kind}
    if attrs:
        made["attrs"] = attrs
    if content:
        made["content"] = list(content)
    return made


def text(words: str, marks: Marks = ()) -> EditorNode:
    made: EditorNode = {"type": "text", "text": words}
    if marks:
        made["marks"] = list(marks)
    return made


def paragraph(inline: Sequence[EditorNode] = ()) -> EditorNode:
    return node("paragraph", inline, id=str(uuid4()))


def heading(level: int, inline: Sequence[EditorNode]) -> EditorNode:
    return node("heading", inline, id=str(uuid4()), level=level)


def lines(words: str) -> list[EditorNode]:
    """Words kept exactly, with a break where each line ends."""
    found: list[EditorNode] = []
    for number, line in enumerate(words.split("\n")):
        if number:
            found.append(node("hardBreak"))
        if line:
            found.append(text(line))
    return found
