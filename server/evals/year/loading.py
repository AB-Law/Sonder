"""Reads the marked-up notes, so each answer comes from the words themselves.

The marks are explained in this folder's README.
"""

import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

from evals.dataset import normal
from evals.schemas import ExpectedItem, Link, Note, NoteKind, SearchCase
from sonder.extraction.service import ItemType
from sonder.graph.service import LinkKind

YEAR = Path(__file__).resolve().parent
MARK = re.compile(r"\{(~?)([^|{}]+)\|([a-z0-9-]+)\}")
# Every third note is kept aside: see the README.
KEPT_ASIDE_EVERY = 3


class BadNoteError(ValueError):
    """A note or the fact sheet is written wrongly."""


@dataclass(frozen=True)
class Known:
    """One line of the fact sheet: a person, place or idea."""

    type: ItemType
    name: str
    also: tuple[str, ...]


@dataclass(frozen=True)
class YearNote:
    note: Note
    # Right to suggest, but missing one is no fault.
    fine: tuple[ExpectedItem, ...]
    kept_aside: bool


@dataclass(frozen=True)
class Year:
    notes: tuple[YearNote, ...]
    related: tuple[tuple[str, str], ...]
    searches: tuple[SearchCase, ...]


@dataclass(frozen=True)
class _Block:
    head: str
    lines: tuple[str, ...]


def load_year(folder: Path = YEAR) -> Year:
    world = _world(folder / "world.txt")
    blocks = [
        block
        for file in sorted((folder / "notes").glob("*.md"))
        for block in _blocks(file.read_text(encoding="utf-8"))
    ]
    notes = tuple(
        _note(block, world, position % KEPT_ASIDE_EVERY == KEPT_ASIDE_EVERY - 1)
        for position, block in enumerate(blocks)
    )
    related = tuple(
        (other, block.head.split()[0])
        for block in blocks
        for line in block.lines
        if line.startswith("~ ")
        for other in line[2:].split()
    )
    return Year(notes, related, _searches(folder / "searches.txt"))


def _lines(path: Path) -> Iterator[str]:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            yield line


def _world(path: Path) -> dict[str, Known]:
    world: dict[str, Known] = {}
    for line in _lines(path):
        who, kind, name, also = (part.strip() for part in line.split("|"))
        if who in world:
            raise BadNoteError(f"{who} is on the fact sheet twice")
        others = tuple(other.strip() for other in also.split(";") if other.strip())
        world[who] = Known(ItemType(kind), name, others)
    return world


def _searches(path: Path) -> tuple[SearchCase, ...]:
    return tuple(
        SearchCase(words=words.strip(), finds=finds.strip())
        for words, finds in (line.split("|") for line in _lines(path))
    )


def _blocks(text: str) -> Iterator[_Block]:
    for part in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        head, *lines = part.rstrip().split("\n")
        yield _Block(head, tuple(lines))


def _note(block: _Block, world: Mapping[str, Known], kept_aside: bool) -> YearNote:
    note_id, kind = block.head.split()
    body = "\n".join(
        line for line in block.lines if not line.startswith(("> ", "~ "))
    ).strip()
    said: dict[str, list[str]] = {}
    wanted: set[str] = set()
    for mark, words, who in MARK.findall(body):
        if who not in world:
            raise BadNoteError(f"{note_id}: {who} is not on the fact sheet")
        said.setdefault(who, []).append(words)
        if not mark:
            wanted.add(who)
    items = {who: _item(who, words, world[who]) for who, words in said.items()}
    note = Note(
        id=note_id,
        kind=NoteKind(kind),
        text=MARK.sub(r"\2", body),
        items=tuple(item for who, item in items.items() if who in wanted),
        links=tuple(
            _link(note_id, line, items, wanted)
            for line in block.lines
            if line.startswith("> ")
        ),
    )
    fine = tuple(item for who, item in items.items() if who not in wanted)
    return YearNote(note, fine, kept_aside)


def _item(who: str, words: list[str], known: Known) -> ExpectedItem:
    name = words[0]
    others: dict[str, str] = {}
    for other in (*words[1:], known.name, *known.also):
        others.setdefault(normal(other), other)
    others.pop(normal(name), None)
    return ExpectedItem(
        who=who, type=known.type, name=name, also=tuple(others.values())
    )


def _link(
    note_id: str, line: str, items: Mapping[str, ExpectedItem], wanted: set[str]
) -> Link:
    source, kind, target = line[2:].split()
    # A link may name something that is only fine to mention, but must not ask
    # a model to find it.
    for who in (source, target):
        if who not in items:
            raise BadNoteError(f"{note_id}: the link names {who}, not in the note")
    return Link(
        source=items[source].name, kind=LinkKind(kind), target=items[target].name
    )
