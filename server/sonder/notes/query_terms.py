"""Reads what was typed into the words a note must have and must not have.

It reads like a web search: "a phrase" in quotes, -word to leave out, and or.
"""

import re
import unicodedata
from dataclasses import dataclass

# An optional minus, then a quoted phrase or a single word.
_TERM = re.compile(r'(-?)(?:("[^"]*"?)|([^\s"]+))')


@dataclass(frozen=True)
class Terms:
    """One side of an "or". Each term is a word or a quoted phrase."""

    wanted: tuple[str, ...]
    unwanted: tuple[str, ...]


def terms_of(words: str) -> tuple[Terms, ...]:
    """The choices a note can satisfy. A choice with nothing wanted is dropped."""
    choices: list[list[tuple[bool, str]]] = [[]]
    for minus, phrase, word in _TERM.findall(unicodedata.normalize("NFC", words)):
        if not minus and word.lower() == "or":
            choices.append([])
        else:
            choices[-1].append((bool(minus), phrase or word))
    found = (
        Terms(
            wanted=tuple(term for left_out, term in choice if not left_out),
            unwanted=tuple(term for left_out, term in choice if left_out),
        )
        for choice in choices
    )
    return tuple(terms for terms in found if terms.wanted)
