"""ASST-9: a made-up quote is dropped, never shown. No database."""

from uuid import uuid4

import pytest

from sonder.assistant.answer_points import checked
from sonder.assistant.answer_shape import ModelAnswer, ModelPoint
from sonder.assistant.broad_questions import needs_every_note
from sonder.assistant.quote_check import found_quote
from sonder.notes.service import PrivacyLevel
from sonder.search.question_service import Passage

WORDS = "I don\u2019t want the prize.  I want someone to find the work."


def passage(text: str) -> Passage:
    return Passage(
        note_id=uuid4(),
        note_name="A note",
        paragraph_id=uuid4(),
        text=text,
        level=PrivacyLevel.CLOUD_ALLOWED,
    )


def answer(*points: ModelPoint) -> ModelAnswer:
    return ModelAnswer(needs_every_note=False, points=points)


def point(quote: str, number: int = 0, says: str = "You said so.") -> ModelPoint:
    return ModelPoint(says=says, passage=number, quote=quote)


@pytest.mark.parametrize(
    ("quote", "shown"),
    [
        ("i don't want the prize.", "I don\u2019t want the prize"),
        ('"I want someone to find"', "I want someone to find"),
        ("the prize. I want…", "the prize.  I want"),
    ],
)
def test_the_quote_shown_is_cut_from_the_paragraph(quote: str, shown: str) -> None:
    assert found_quote(quote, WORDS) == shown


@pytest.mark.parametrize(
    "quote",
    [
        "I want the prize",
        "someone to find my work",
        "ant the prize",
        "prize",
        "",
        "…",
    ],
)
def test_asst_9_a_quote_that_is_not_there_is_refused(quote: str) -> None:
    assert found_quote(quote, WORDS) is None


def test_one_word_will_do_when_it_is_all_there_is() -> None:
    assert found_quote("Ambition", "Ambition.") == "Ambition"


def test_asst_9_a_made_up_point_is_dropped_and_the_rest_kept() -> None:
    sent = (passage("Buy bin bags"), passage(WORDS))

    kept = checked(
        answer(
            point("I love winning prizes", 1),
            # The wrong number: found in the other paragraph.
            point("find the work", 7),
            point("Buy bin bags", -1),
            point("Buy bin bags", 0, 'You wrote "I adore winning" once.'),
        ),
        sent,
    )

    assert [(k.quote, k.passage) for k in kept] == [
        ("find the work", sent[1]),
        ("Buy bin bags", sent[0]),
    ]


@pytest.mark.parametrize(
    "question",
    [
        "What themes keep coming back in my notes?",
        "Are there recurring patterns?",
        "Which characters are alike?",
        "What do I write about most often?",
        "Summarise all my notes",
        "What have I written about the most?",
    ],
)
def test_a_question_that_needs_every_note_is_spotted(question: str) -> None:
    assert needs_every_note(question)


@pytest.mark.parametrize(
    "question",
    [
        "What have I written about ambition?",
        "What did I decide about the canal walk?",
        "What does Maya want?",
        "What did I think of the theme park?",
        "How often should the basil be watered?",
        "What did I write about all the rain?",
    ],
)
def test_an_ordinary_question_is_not(question: str) -> None:
    assert not needs_every_note(question)
