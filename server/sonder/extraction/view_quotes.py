"""Keeps the views whose words and topic are really there. No database, no AI."""

from collections.abc import Sequence

from sonder.extraction.view_answers import ReadView, ViewsRead
from sonder.graph.stated_view_service import NewView, Topic, name_key
from sonder.notes.service import Paragraph


def kept_views(
    read: ViewsRead, paragraphs: Sequence[Paragraph], topics: Sequence[Topic]
) -> tuple[NewView, ...]:
    """A view needs a quote that is in a paragraph, and a topic already found."""
    found: dict[tuple[str, str], NewView] = {}
    for view in read.views:
        quote = view.quote.strip()
        passage = next((p.id for p in paragraphs if quote and quote in p.text), None)
        topic = _topic(view, topics)
        if passage is not None and topic is not None:
            new = NewView(topic=topic, passage_id=passage, quote=quote)
            found.setdefault((name_key(topic.name), quote), new)
    return tuple(found.values())


def _topic(view: ReadView, topics: Sequence[Topic]) -> Topic | None:
    """The topic the model named, or else the one its quote names."""
    said = name_key(view.topic)
    for topic in topics:
        if said in _keys(topic):
            return topic
    words = f" {name_key(view.quote)} "
    named = (t for t in topics if any(f" {key} " in words for key in _keys(t)))
    return next(named, None)


def _keys(topic: Topic) -> tuple[str, ...]:
    return tuple(name_key(name) for name in (topic.name, *topic.also))
