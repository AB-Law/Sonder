"""Asks a model which candidates a found name really means."""

from collections.abc import Sequence
from dataclasses import dataclass

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AiGateway, AiRequest, InvalidAnswerError
from sonder.extraction.candidates import Candidate
from sonder.extraction.match_answers import Comparison, Verdict
from sonder.notes.service import ParagraphKey

TASK = "match_name"
# More than this shares a name, and it is left to you.
MOST_COMPARED = 5


@dataclass(frozen=True)
class Judgement:
    """What the model said of one candidate, and from which paragraphs."""

    verdict: Verdict
    reason: str = ""
    # False if no model was asked, so that "unsure" is not its answer.
    asked: bool = True


def paragraphs_read(
    found: ParagraphKey, candidates: Sequence[Candidate]
) -> tuple[ParagraphKey, ...]:
    """What is sent: a reason may draw on any of it.

    A note and an item can be shown by one paragraph, which is sent once.
    """
    return tuple(dict.fromkeys((found, *(k for c in candidates for k in c.passages))))


async def compare(
    gateway: AiGateway,
    owner: AccountId,
    found: ParagraphKey,
    candidates: Sequence[Candidate],
) -> tuple[Judgement, ...]:
    """One judgement for each candidate.

    All candidates go in one request, so one private paragraph keeps the whole
    comparison on your computer. If any cannot be read by AI, none is sent.
    """
    unsure = (Judgement(Verdict.UNSURE, asked=False),) * len(candidates)
    if len(candidates) > MOST_COMPARED or not all(c.passages for c in candidates):
        return unsure
    keys = list(dict.fromkeys(key for c in candidates for key in c.passages))
    request = AiRequest(task=TASK, passages=(found, *keys))
    answer = await _ask(gateway, owner, request)
    if len(answer.verdicts) != len(keys):
        return unsure
    said = dict(zip(keys, answer.verdicts, strict=True))
    # A wrong number of reasons cannot be matched up, so none is used.
    why = (
        dict(zip(keys, answer.reasons, strict=True))
        if len(answer.reasons) == len(keys)
        else {}
    )
    return tuple(_judged(c, said, why) for c in candidates)


def _judged(
    candidate: Candidate,
    said: dict[ParagraphKey, Verdict],
    why: dict[ParagraphKey, str],
) -> Judgement:
    each = [said[key] for key in candidate.passages]
    verdict = _any(each) if candidate.entity_id else _one(each)
    # The reason of a paragraph that was judged so, if one was.
    best = next(
        (key for key in candidate.passages if said[key] is verdict),
        candidate.passages[0],
    )
    return Judgement(verdict, why.get(best, ""))


def _any(said: list[Verdict]) -> Verdict:
    """An item's mentions are of one thing, so fitting one of them is enough.

    It is different if half of them do not fit: a mention may say very little.
    """
    if Verdict.SAME in said:
        return Verdict.SAME
    unfit = said.count(Verdict.DIFFERENT)
    return Verdict.DIFFERENT if 2 * unfit >= len(said) else Verdict.UNSURE


def _one(said: list[Verdict]) -> Verdict:
    """A note's paragraphs together. Disagreement is not sure."""
    if Verdict.SAME in said:
        return Verdict.UNSURE if Verdict.DIFFERENT in said else Verdict.SAME
    return Verdict.DIFFERENT if Verdict.DIFFERENT in said else Verdict.UNSURE


async def _ask(gateway: AiGateway, owner: AccountId, request: AiRequest) -> Comparison:
    """One retry for a broken answer, as when reading a note."""
    try:
        return await gateway.ask(owner, request, Comparison)
    except InvalidAnswerError:
        return await gateway.ask(owner, request, Comparison)
