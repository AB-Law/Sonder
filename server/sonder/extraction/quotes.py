"""Keeps only what the note really says. No database and no AI calls."""

from collections.abc import Sequence
from uuid import UUID

from sonder.extraction.answers import NoteReading, ReadItem, ReadLink
from sonder.extraction.findings import FoundItem, FoundLink
from sonder.notes.service import Paragraph


def kept(
    reading: NoteReading, paragraphs: Sequence[Paragraph]
) -> tuple[tuple[FoundItem, ...], tuple[FoundLink, ...]]:
    """The items and links with a real quote. The same one twice is kept once.

    A link also needs both of its ends to be items that were kept.
    """
    found = (_item(item, paragraphs) for item in reading.items)
    items = tuple(dict.fromkeys(item for item in found if item is not None))
    known = {item.name.casefold() for item in items}
    joined = (_link(link, paragraphs, known) for link in reading.links)
    links = tuple(dict.fromkeys(link for link in joined if link is not None))
    return items, links


def _item(item: ReadItem, paragraphs: Sequence[Paragraph]) -> FoundItem | None:
    name, quote = item.name.strip(), item.quote.strip()
    where = _paragraph_holding(quote, paragraphs)
    if not name or where is None:
        return None
    return FoundItem(type=item.type, name=name, quote=quote, paragraph_id=where)


def _link(
    link: ReadLink, paragraphs: Sequence[Paragraph], known: set[str]
) -> FoundLink | None:
    source, target = link.source.strip(), link.target.strip()
    quote = link.quote.strip()
    where = _paragraph_holding(quote, paragraphs)
    start, end = source.casefold(), target.casefold()
    # A link from a thing to itself says nothing.
    if where is None or start == end or not {start, end} <= known:
        return None
    return FoundLink(
        source=source, kind=link.kind, target=target, quote=quote, paragraph_id=where
    )


def _paragraph_holding(quote: str, paragraphs: Sequence[Paragraph]) -> UUID | None:
    """The first paragraph with exactly these words. No words are in none."""
    if not quote:
        return None
    return next((p.id for p in paragraphs if quote in p.text), None)
