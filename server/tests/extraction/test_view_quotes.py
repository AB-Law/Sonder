"""CLAM-5: a view is kept only with words and a topic that are really there."""

from uuid import uuid4

from sonder.extraction.view_answers import ReadView, ViewsRead
from sonder.extraction.view_quotes import kept_views
from sonder.graph.stated_view_service import NewView, Topic
from sonder.notes.service import Paragraph

SAID = Paragraph(id=uuid4(), text="I think remote work is better.")
TOPIC = Topic(name="Remote work", also=("WFH",))


def kept(*views: tuple[str, str]) -> tuple[NewView, ...]:
    read = ViewsRead(views=tuple(ReadView(topic=t, quote=q) for t, q in views))
    return kept_views(read, (SAID,), (TOPIC,))


def test_clam_5_a_view_whose_quote_is_not_in_the_note_is_dropped() -> None:
    assert kept(("remote work", "Offices are better."), ("remote work", " ")) == ()


def test_a_view_about_something_not_found_is_dropped() -> None:
    assert kept(("lunch", "I think")) == ()


def test_a_topic_goes_by_any_of_its_names_or_is_named_in_the_quote() -> None:
    by_name = kept(("wfh", "is better"))
    by_quote = kept(("home working", "I think remote work is better"))

    assert [(v.topic.name, v.passage_id) for v in by_name + by_quote] == [
        ("Remote work", SAID.id),
        ("Remote work", SAID.id),
    ]


def test_the_same_view_twice_is_kept_once() -> None:
    assert len(kept(("wfh", "is better"), ("remote work", "is better"))) == 1
