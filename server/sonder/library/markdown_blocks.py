"""Turns Markdown blocks into editor blocks.

Anything the editor cannot show is kept as its words, never dropped.
"""

from collections.abc import Callable, Mapping, Sequence
from itertools import groupby

from markdown_it.token import Token
from markdown_it.tree import SyntaxTreeNode

from sonder.library.editor_nodes import (
    NOTE_LINK,
    PICTURE,
    EditorNode,
    heading,
    lines,
    node,
    paragraph,
)
from sonder.library.markdown_words import Lookups, read_words

# The editor has three sizes of heading.
_SMALLEST_HEADING = 3
_TICKS = {"[ ]": False, "[x]": True, "[X]": True}


class Blocks:
    def __init__(self, lookups: Lookups, used_labels: frozenset[str]) -> None:
        self._lookups = lookups
        self._used = used_labels
        self._writers: Mapping[str, Callable[[SyntaxTreeNode], list[EditorNode]]] = {
            "paragraph": self._paragraph,
            "heading": self._heading,
            "blockquote": self._quote,
            "bullet_list": self._bullets,
            "ordered_list": self._numbers,
            "table": self._table,
            "hr": lambda _: [node("horizontalRule")],
            "fence": self._code,
            "code_block": self._code,
            "html_block": self._source,
            "definition": self._definition,
        }

    def read(self, blocks: Sequence[SyntaxTreeNode]) -> list[EditorNode]:
        return [made for block in blocks for made in self._block(block)]

    def _block(self, block: SyntaxTreeNode) -> list[EditorNode]:
        writer = self._writers.get(block.type)
        return writer(block) if writer else self._source(block)

    def _words(self, block: SyntaxTreeNode) -> list[EditorNode]:
        """The words of a block that holds one `inline` token."""
        tokens = [
            token
            for child in block.children
            if child.token is not None
            for token in child.token.children or []
        ]
        return read_words(tokens, self._lookups)

    def _paragraph(self, block: SyntaxTreeNode) -> list[EditorNode]:
        return _around_pictures(self._words(block))

    def _heading(self, block: SyntaxTreeNode) -> list[EditorNode]:
        words = self._words(block)
        kept = [part for part in words if part["type"] != PICTURE]
        pictures = [part for part in words if part["type"] == PICTURE]
        level = min(int(block.tag.removeprefix("h")), _SMALLEST_HEADING)
        return [heading(level, kept), *pictures] if kept else pictures

    def _quote(self, block: SyntaxTreeNode) -> list[EditorNode]:
        return [node("blockquote", self.read(block.children) or [paragraph()])]

    def _bullets(self, block: SyntaxTreeNode) -> list[EditorNode]:
        """Ticked and plain items that share a Markdown list get a list each."""
        made: list[EditorNode] = []
        for ticks, items in groupby(block.children, key=lambda i: _tick(i) is not None):
            if ticks:
                made.append(node("taskList", [self._task(item) for item in items]))
            else:
                made.append(node("bulletList", [self._item(item) for item in items]))
        return made

    def _numbers(self, block: SyntaxTreeNode) -> list[EditorNode]:
        start = int(block.attrs.get("start", 1))
        items = [self._item(item) for item in block.children]
        return [node("orderedList", items, start=start)]

    def _item(self, item: SyntaxTreeNode) -> EditorNode:
        return node("listItem", _opened(self.read(item.children)))

    def _task(self, item: SyntaxTreeNode) -> EditorNode:
        ticked = _tick(item) is True
        _untick(item)
        return node("taskItem", _opened(self.read(item.children)), checked=ticked)

    def _table(self, block: SyntaxTreeNode) -> list[EditorNode]:
        rows = [row for part in block.children for row in part.children]
        return [node("table", [self._row(row) for row in rows])]

    def _row(self, row: SyntaxTreeNode) -> EditorNode:
        return node("tableRow", [self._cell(cell) for cell in row.children])

    def _cell(self, cell: SyntaxTreeNode) -> EditorNode:
        kind = "tableHeader" if cell.type == "th" else "tableCell"
        return node(kind, _around_pictures(self._words(cell)) or [paragraph()])

    def _code(self, block: SyntaxTreeNode) -> list[EditorNode]:
        """The editor has no code blocks, so the lines stay as ordinary words."""
        words = f"{block.info.strip()}\n{block.content}".strip("\n")
        return [paragraph(lines(words))] if words else []

    def _source(self, block: SyntaxTreeNode) -> list[EditorNode]:
        words = block.content.strip("\n")
        return [paragraph(lines(words))] if words else []

    def _definition(self, block: SyntaxTreeNode) -> list[EditorNode]:
        """`[label]: address` shows nowhere. Unless a link used it, keep it."""
        token: Token | None = block.token
        if token is None or token.meta.get("id") in self._used:
            return []
        label, address = token.meta.get("label"), token.meta.get("url")
        title = token.meta.get("title")
        words = f"[{label}]: {address}" + (f' "{title}"' if title else "")
        return [paragraph(lines(words))]


def _around_pictures(words: Sequence[EditorNode]) -> list[EditorNode]:
    """A picture is a block of its own, so the words around it are split."""
    made: list[EditorNode] = []
    for is_picture, run in groupby(words, key=lambda part: part["type"] == PICTURE):
        parts = list(run)
        if is_picture:
            made += parts
        elif any(_shows(part) for part in parts):
            made.append(paragraph(parts))
    return made


def _shows(part: EditorNode) -> bool:
    return part["type"] == NOTE_LINK or bool(str(part.get("text", "")).strip())


def _opened(blocks: list[EditorNode]) -> list[EditorNode]:
    """A list item of the editor starts with a paragraph."""
    if blocks and blocks[0]["type"] == "paragraph":
        return blocks
    return [paragraph(), *blocks]


def _first_words(item: SyntaxTreeNode) -> Token | None:
    """The `inline` token of an item's first paragraph."""
    if not item.children or item.children[0].type != "paragraph":
        return None
    return item.children[0].children[0].token


def _tick(item: SyntaxTreeNode) -> bool | None:
    """Whether the item's box is ticked. None if it has no box."""
    inline = _first_words(item)
    if inline is None or inline.content[3:4] not in ("", " ", "\n"):
        return None
    return _TICKS.get(inline.content[:3])


def _untick(item: SyntaxTreeNode) -> None:
    inline = _first_words(item)
    if inline is not None and inline.children:
        first = inline.children[0]
        first.content = first.content[3:].removeprefix(" ")
