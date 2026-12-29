"""Keeps the paragraphs given for a question within what the local model reads.

No tokenizer is here, so the size is estimated on the high side. A model given
too much refuses it with an error: text is never cut.
"""

from collections.abc import Iterable, Iterator
from math import ceil
from typing import Protocol

# The local model reads 16,384 tokens. The rest is left for the instructions,
# the question, earlier turns and the answer.
MOST_TOKENS = 9_000
MOST_PASSAGES = 40
# What labelling one paragraph costs, such as its ID.
_LABEL_TOKENS = 50


class Sized(Protocol):
    @property
    def note_name(self) -> str: ...
    @property
    def text(self) -> str: ...


def estimated_tokens(text: str) -> int:
    """About three plain English characters, or one of any other, is a token."""
    plain = sum(character.isascii() for character in text)
    return ceil(plain / 3) + len(text) - plain


def fitting[Passage: Sized](passages: Iterable[Passage]) -> Iterator[Passage]:
    """The best that fit, in order. One too big is passed over, not cut."""
    room, count = MOST_TOKENS, 0
    for passage in passages:
        cost = _LABEL_TOKENS + estimated_tokens(passage.note_name + passage.text)
        if cost <= room and count < MOST_PASSAGES:
            room -= cost
            count += 1
            yield passage
