"""Reads the words inside one Markdown block: marks, links, breaks and pictures.

A picture comes back among the words. The caller moves it into its own block.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from urllib.parse import unquote

from markdown_it.token import Token

from sonder.library.editor_nodes import (
    NOTE_LINK,
    PICTURE,
    EditorNode,
    Marks,
    node,
    text,
)
from sonder.library.obsidian_syntax import WikiLink, pieces

# The ID of the image kept for a file's picture, or None to keep it as words.
Picture = Callable[[str], str | None]


@dataclass(frozen=True)
class NoteTarget:
    """The note another file becomes."""

    note_id: str
    name: str
    # The file's own name, without its ending.
    file_name: str


# The note a link to another file leads to, or None to keep it as words.
NoteLookup = Callable[[str], NoteTarget | None]


def no_picture(_address: str) -> str | None:
    return None


def no_note(_address: str) -> NoteTarget | None:
    return None


@dataclass(frozen=True)
class Wiki:
    """What a name inside `[[ ]]` leads to."""

    note: NoteLookup
    picture: Picture


@dataclass(frozen=True)
class Lookups:
    """What an address written in a file leads to."""

    picture: Picture = no_picture
    note: NoteLookup = no_note
    # None where `[[ ]]` is only words.
    wiki: Wiki | None = None


_MARKS = {"em": "italic", "strong": "bold", "s": "strike"}
# The export writes these two as HTML, as Markdown has no sign for them.
_TAGS = {
    "<u>": ("underline", 1),
    "</u>": ("underline", -1),
    "<mark>": ("highlight", 1),
    "</mark>": ("highlight", -1),
}
_BREAKS = frozenset({"<br>", "<br/>", "<br />"})
_LINKABLE = ("http://", "https://")


def read_words(tokens: Sequence[Token], lookups: Lookups) -> list[EditorNode]:
    """The editor's inline nodes for the children of one `inline` token."""
    reader = _Reader(lookups, _paired(tokens))
    for place, token in enumerate(tokens):
        reader.read(place, token)
    return _joined(reader.found)


def _paired(tokens: Sequence[Token]) -> frozenset[int]:
    """Where the tags are that have a partner. A lone tag stays as words."""
    waiting: dict[str, list[int]] = {}
    paired: set[int] = set()
    for place, token in enumerate(tokens):
        tag = _TAGS.get(token.content.lower()) if token.type == "html_inline" else None
        if tag is None:
            continue
        mark, step = tag
        if step > 0:
            waiting.setdefault(mark, []).append(place)
        elif waiting.get(mark):
            paired |= {waiting[mark].pop(), place}
    return frozenset(paired)


class _Reader:
    def __init__(self, lookups: Lookups, paired: frozenset[int]) -> None:
        self.found: list[EditorNode] = []
        self._lookups = lookups
        self._paired = paired
        self._marks: list[str] = []
        # The address of the open link, and how much was found before it.
        self._link: tuple[str, int] | None = None

    def read(self, place: int, token: Token) -> None:
        kind, _, edge = token.type.rpartition("_")
        if token.type == "text":
            self._text(token.content)
        elif token.type == "code_inline":
            self._add(token.content)
        elif token.type in ("softbreak", "hardbreak"):
            self.found.append(node("hardBreak"))
        elif kind in _MARKS:
            self._mark(_MARKS[kind], 1 if edge == "open" else -1)
        elif kind == "link":
            self._open(token) if edge == "open" else self._close()
        elif token.type == "image":
            self._image(token)
        else:
            self._html(place, token.content)

    def _add(self, words: str) -> None:
        if not words:
            return
        marks: Marks = tuple({"type": name} for name in dict.fromkeys(self._marks))
        if self._link and _linkable(self._link[0]):
            marks += (_link_mark(self._link[0]),)
        self.found.append(text(words, marks))

    def _text(self, words: str) -> None:
        wiki = self._lookups.wiki
        if wiki is None or self._link:
            self._add(words)
            return
        for piece in pieces(words):
            if isinstance(piece, WikiLink):
                self._wiki(piece, wiki)
            else:
                self._add(piece)

    def _wiki(self, link: WikiLink, wiki: Wiki) -> None:
        """A name that leads nowhere stays as written."""
        image = wiki.picture(link.target) if link.embedded else None
        if image is not None:
            # The words after the bar are the picture's width, not a description.
            self.found.append(node(PICTURE, imageId=image, alt=""))
            return
        target = wiki.note(link.target)
        if target is None:
            self._add(link.written)
            return
        start = len(self.found)
        label = link.alias or link.target
        self._add(label)
        self._note_link(start, label, link.target, target)

    def _mark(self, name: str, step: int) -> None:
        if step > 0:
            self._marks.append(name)
        else:
            self._marks.remove(name)

    def _html(self, place: int, source: str) -> None:
        if place in self._paired:
            self._mark(*_TAGS[source.lower()])
        elif source.lower() in _BREAKS:
            self.found.append(node("hardBreak"))
        else:
            self._add(source)

    def _open(self, token: Token) -> None:
        self._link = (str(token.attrGet("href") or ""), len(self.found))

    def _close(self) -> None:
        if self._link is None:
            return
        address, start = self._link
        inside = self.found[start:]
        label = "".join(str(part.get("text", "")) for part in inside)
        worded = any("text" in part for part in inside)
        if _linkable(address):
            # A link with no words, or only a picture, still keeps its address.
            if not worded:
                self._add(address)
            self._link = None
            return
        self._link = None
        target = self._lookups.note(address) if address else None
        if target is not None:
            self._note_link(start, label.strip(), address, target)
        elif address and address.removeprefix("mailto:") != label:
            self._add(f" ({address})" if worded else address)

    def _note_link(
        self, start: int, label: str, address: str, target: NoteTarget
    ) -> None:
        """Words that only name the note give way to the link. Others stay."""
        link = node(NOTE_LINK, noteId=target.note_id, name=target.name)
        names = {target.name, target.file_name, address, unquote(address), ""}
        if label.casefold() in {name.casefold() for name in names}:
            self.found[start:] = [
                part for part in self.found[start:] if "text" not in part
            ]
            self.found.append(link)
            return
        self._add(" (")
        self.found.append(link)
        self._add(")")

    def _image(self, token: Token) -> None:
        address = str(token.attrGet("src") or "")
        alt = "".join(child.content for child in token.children or [])
        image = self._lookups.picture(unquote(address))
        if image is not None:
            self.found.append(node(PICTURE, imageId=image, alt=alt))
        elif _linkable(address):
            self.found.append(text(alt or address, (_link_mark(address),)))
        else:
            self._add(f"{alt} ({address})" if alt else address)


def _link_mark(address: str) -> EditorNode:
    return {"type": "link", "attrs": {"href": address}}


def _linkable(address: str) -> bool:
    return address.lower().startswith(_LINKABLE)


def _joined(parts: list[EditorNode]) -> list[EditorNode]:
    """One text node for neighbours with the same marks, as the editor keeps them."""
    joined: list[EditorNode] = []
    for part in parts:
        last = joined[-1] if joined else None
        if last and "text" in part and "text" in last and _same(part, last):
            joined[-1] = {**last, "text": f"{last['text']}{part['text']}"}
        else:
            joined.append(part)
    return joined


def _same(one: EditorNode, other: EditorNode) -> bool:
    return one.get("marks") == other.get("marks")
