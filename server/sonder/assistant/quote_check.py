"""Whether a quote is really in a paragraph. No database and no AI calls.

A model may change the case, the spacing or the kind of quotation mark. What is
shown is cut from the paragraph itself, so it is always the writer's own words.
"""

import re

# Quotes of one word prove nothing, unless the word is all there is.
LEAST_WORDS = 2

# Curly quotation marks and long dashes, as their plain kinds.
_SAME = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
    }
)
_AROUND = " \t\n\"'.,;:\u2026"
_QUOTED_BY_AI = re.compile(r'["\u201c]([^"\u201c\u201d]+)["\u201d]')


def _plain(text: str) -> tuple[str, list[int]]:
    """The text made comparable, and where each of its characters came from."""
    letters: list[str] = []
    origin: list[int] = []
    for index, char in enumerate(text.translate(_SAME)):
        if char.isspace():
            if not letters or letters[-1] == " ":
                continue
            letters.append(" ")
        else:
            lowered = char.lower()
            letters.append(lowered if len(lowered) == 1 else char)
        origin.append(index)
    return "".join(letters), origin


def _cuts_a_word(text: str, start: int, end: int) -> bool:
    before = start > 0 and text[start - 1].isalnum() and text[start].isalnum()
    after = end < len(text) and text[end].isalnum() and text[end - 1].isalnum()
    return before or after


def found_quote(quote: str, paragraph: str) -> str | None:
    """The paragraph's own words that match the quote, or None."""
    wanted = _plain(quote)[0].strip(_AROUND)
    text, origin = _plain(paragraph)
    if not wanted:
        return None
    if len(wanted.split()) < LEAST_WORDS and wanted != text.strip(_AROUND):
        return None
    start = text.find(wanted)
    while start >= 0:
        end = start + len(wanted)
        if not _cuts_a_word(text, start, end):
            return paragraph[origin[start] : origin[end - 1] + 1]
        start = text.find(wanted, start + 1)
    return None


def quotes_only_real_words(says: str, paragraphs: tuple[str, ...]) -> bool:
    """False if the AI's own sentence puts made-up words in quotation marks."""
    return all(
        len(quoted.split()) < LEAST_WORDS
        or any(found_quote(quoted, paragraph) for paragraph in paragraphs)
        for quoted in _QUOTED_BY_AI.findall(says)
    )
