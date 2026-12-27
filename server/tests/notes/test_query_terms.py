"""How what is typed into search is read."""

import pytest

from sonder.notes.query_terms import Terms, terms_of


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("goa  trip", [Terms(("goa", "trip"), ())]),
        ('"red kite" -blue', [Terms(('"red kite"',), ("blue",))]),
        ('-"red kite" hill', [Terms(("hill",), ('"red kite"',))]),
        ("goa OR pune", [Terms(("goa",), ()), Terms(("pune",), ())]),
        ('"or"', [Terms(('"or"',), ())]),
        ('"not closed', [Terms(('"not closed',), ())]),
        ("-goa", []),
        ("or", []),
    ],
)
def test_words_are_split_like_a_web_search(typed: str, expected: list[Terms]) -> None:
    assert list(terms_of(typed)) == expected
