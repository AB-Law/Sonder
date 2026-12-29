"""The main words of a question, and how much is kept for the model."""

from dataclasses import dataclass

from sonder.search.context_limit import (
    MOST_PASSAGES,
    MOST_TOKENS,
    estimated_tokens,
    fitting,
)
from sonder.search.main_words import MOST_WORDS, main_words


@dataclass(frozen=True)
class Piece:
    text: str
    note_name: str = ""


def test_only_the_words_a_question_is_about_are_kept() -> None:
    asked = ["what", "have", "i", "written", "about", "ambition", "and", "maya", "s"]

    assert main_words(asked) == ("ambition", "maya")


def test_a_very_long_question_keeps_a_few_words() -> None:
    assert len(main_words(f"word{n}" for n in range(100))) == MOST_WORDS


def test_other_alphabets_are_counted_as_bigger() -> None:
    assert estimated_tokens("abcdef") == 2
    assert estimated_tokens("महत्व") == 5


def test_one_too_big_is_passed_over_and_the_rest_kept_in_order() -> None:
    huge = Piece("x" * MOST_TOKENS * 4)

    kept = list(fitting([Piece("first"), huge, Piece("last")]))

    assert kept == [Piece("first"), Piece("last")]


def test_the_total_and_the_number_are_capped() -> None:
    long = [Piece("word " * 600)] * 20
    short = [Piece("a")] * 100

    assert sum(estimated_tokens(p.text) for p in fitting(long)) <= MOST_TOKENS
    assert len(list(fitting(short))) == MOST_PASSAGES
