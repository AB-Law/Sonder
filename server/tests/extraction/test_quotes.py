"""What a model says is kept only if the note says it."""

from uuid import uuid4

from sonder.extraction.answers import NoteReading, ReadItem, ReadLink
from sonder.extraction.findings import ItemType
from sonder.extraction.quotes import kept
from sonder.graph.service import LinkKind
from sonder.notes.service import Paragraph

FIRST = Paragraph(id=uuid4(), text="Coffee late with Priya.")
SECOND = Paragraph(id=uuid4(), text="Slept badly in Leeds.")
NOTE = (FIRST, SECOND)


def item(name: str, quote: str, kind: ItemType = ItemType.IDEA) -> ReadItem:
    return ReadItem(type=kind, name=name, quote=quote)


def link(source: str, target: str, quote: str) -> ReadLink:
    return ReadLink(source=source, kind=LinkKind.CAUSES, target=target, quote=quote)


COFFEE = item("coffee", "Coffee late")
SLEEP = item("bad sleep", "Slept badly")


def test_extr_1_an_item_whose_quote_is_not_in_the_note_is_dropped() -> None:
    reading = NoteReading(
        items=(
            item("Priya", "with Priya", ItemType.PERSON),
            item("Sam", "Sam rang", ItemType.PERSON),
            item("Leeds", "slept badly in leeds", ItemType.PLACE),
            item("nothing", "   "),
            item("  ", "Coffee late"),
            item("both", "Priya.\nSlept"),
        ),
        links=(),
    )

    items, _ = kept(reading, NOTE)

    assert [(found.name, found.paragraph_id) for found in items] == [
        ("Priya", FIRST.id)
    ]


def test_an_item_said_twice_is_kept_once() -> None:
    items, _ = kept(NoteReading(items=(COFFEE, COFFEE), links=()), NOTE)

    assert len(items) == 1


def test_a_link_needs_a_real_quote_and_two_kept_items() -> None:
    reading = NoteReading(
        items=(COFFEE, SLEEP, item("Sam", "Sam rang")),
        links=(
            link("Coffee", "bad sleep", "Slept badly"),
            link("coffee", "bad sleep", "coffee ruins sleep"),
            link("coffee", "Sam", "Coffee late"),
            link("coffee", "Coffee", "Coffee late"),
        ),
    )

    _, links = kept(reading, NOTE)

    assert [(found.source, found.paragraph_id) for found in links] == [
        ("Coffee", SECOND.id)
    ]
