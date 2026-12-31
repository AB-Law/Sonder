"""Keeps the points of a model's answer that its quotes bear out.

No database and no AI calls.
"""

from sonder.assistant.answer_schemas import Frozen
from sonder.assistant.answer_shape import ModelAnswer, ModelPoint
from sonder.assistant.quote_check import found_quote, quotes_only_real_words
from sonder.search.question_service import Passage

MOST_POINTS = 6
MOST_SAID = 300


class Checked(Frozen):
    says: str
    quote: str
    passage: Passage


def checked(answer: ModelAnswer, sent: tuple[Passage, ...]) -> tuple[Checked, ...]:
    """The points whose quote is in a paragraph the model was sent."""
    kept: dict[tuple[str, str], Checked] = {}
    for point in answer.points:
        if found := _checked(point, sent):
            kept.setdefault((found.says, found.quote), found)
    return tuple(kept.values())[:MOST_POINTS]


def _checked(point: ModelPoint, sent: tuple[Passage, ...]) -> Checked | None:
    says = " ".join(point.says.split())[:MOST_SAID]
    texts = tuple(passage.text for passage in sent)
    if not says or not quotes_only_real_words(says, texts):
        return None
    # Models often miscount, so the one named is only tried first.
    named = sent[point.passage : point.passage + 1] if point.passage >= 0 else ()
    for passage in (*named, *sent):
        if quote := found_quote(point.quote, passage.text):
            return Checked(says=says, quote=quote, passage=passage)
    return None
