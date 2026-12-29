"""When two names may mean one thing."""

import pytest

from sonder.extraction.name_rules import alike, same_name


@pytest.mark.parametrize(
    ("first", "second"),
    [("Ada", "ada"), ("The minister", "minister"), ("Rosa  Lane", "rosa lane")],
)
def test_capitals_spacing_and_a_leading_the_do_not_matter(
    first: str, second: str
) -> None:
    assert same_name(first, second)


def test_part_of_a_name_is_alike_but_not_the_same() -> None:
    assert alike("Ada", "Ada Okafor")
    assert not same_name("Ada", "Ada Okafor")


@pytest.mark.parametrize(("first", "second"), [("Ada", "Adam"), ("Ada", " ")])
def test_part_of_a_word_is_not_alike(first: str, second: str) -> None:
    assert not alike(first, second)


def test_a_long_first_line_is_a_sentence_and_not_a_name() -> None:
    assert not alike("Sam", "Sam fixes old boats down in Leeds.")
