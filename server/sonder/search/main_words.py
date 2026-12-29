"""Picks a question's main words: what it is about. No database, no AI."""

from collections.abc import Iterable

# Words that only shape an English question. Other languages keep every word.
# A long list of words reads better as text than as a list of quoted strings.
_FILLER = frozenset(
    """
    a about all am an and any anything are aren as at be been being but by can
    could couldn d did didn do does doesn doing don done else ever find for from
    get give had has have haven having he her here hers him his how i if in into
    is isn it its just know ll m me mention mentioned mine more most my no not
    note notes of on one or our out over re s say said she should show so some
    something t tell than that the their them then there these they thing things
    think this those to up us ve was wasn we were what when where which who whom
    why will with won would write writing written wrote you your
    """.split()  # noqa: SIM905
)
# More than this and the question is a passage of its own.
MOST_WORDS = 20


def main_words(words: Iterable[str]) -> tuple[str, ...]:
    """The words, in lower case, that are worth looking for. Longest first."""
    kept = {word for word in words if word not in _FILLER}
    return tuple(sorted(kept, key=lambda word: (-len(word), word))[:MOST_WORDS])
