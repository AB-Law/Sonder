"""Questions that need every note. No database and no AI calls.

An answer reads only the paragraphs closest to a question, so these are turned
away before a model can guess. The model is also asked to say when it meets one
that is worded differently. The wordings here are English only.
"""

import re

_WRITINGS = r"(notes?|writing|entries|journal|stories|characters|people|ideas)"
_PATTERNS = (
    r"\b(recurring|recurrent|repeated|common) (themes?|patterns?|topics?|ideas?)\b",
    r"\b(themes?|patterns?|topics?)\b.*\b(recur|repeat|keep|across)",
    r"\bkeep(s)? (coming (up|back)|returning|recurring)\b",
    r"\b(most|least) (often|frequently)\b",
    r"\b(write|written|wrote|writing|think|thought|mention(ed)?)( about)? the "
    r"(most|least)\b",
    rf"\bwhich( of my)? {_WRITINGS}\b.*\b(alike|similar|in common)\b",
    r"\b(alike|similar to (each other|one another))\b.*\?",
    rf"\b(all|every one|each) of (my|the) {_WRITINGS}\b",
    rf"\b(summari[sz]e|sum up|go through|compare) "
    rf"(all|every|everything|my {_WRITINGS})",
    r"\bhow many (times|notes|entries|characters|people)\b",
)
_BROAD = re.compile("|".join(f"(?:{pattern})" for pattern in _PATTERNS))


def needs_every_note(question: str) -> bool:
    return _BROAD.search(" ".join(question.lower().split())) is not None
