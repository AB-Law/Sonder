"""Asks a model which candidates a found name really means."""

from collections.abc import Sequence

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AiGateway, AiRequest, InvalidAnswerError
from sonder.extraction.candidates import Candidate
from sonder.extraction.match_answers import Comparison, Verdict
from sonder.notes.service import ParagraphKey

TASK = "match_name"
# More than this shares a name, and it is left to you.
MOST_COMPARED = 5


async def compare(
    gateway: AiGateway,
    owner: AccountId,
    found: ParagraphKey,
    candidates: Sequence[Candidate],
) -> tuple[Verdict, ...]:
    """One verdict for each candidate.

    All candidates go in one request, so one private paragraph keeps the whole
    comparison on your computer. If any cannot be read by AI, none is sent.
    """
    unsure = (Verdict.UNSURE,) * len(candidates)
    if len(candidates) > MOST_COMPARED or not all(c.passages for c in candidates):
        return unsure
    # A note and an item can be shown by one paragraph. The gateway sends it once.
    keys = list(dict.fromkeys(key for c in candidates for key in c.passages))
    request = AiRequest(task=TASK, passages=(found, *keys))
    said = (await _ask(gateway, owner, request)).verdicts
    if len(said) != len(keys):
        return unsure
    verdicts = dict(zip(keys, said, strict=True))
    return tuple(_one([verdicts[key] for key in c.passages]) for c in candidates)


def _one(said: list[Verdict]) -> Verdict:
    """A candidate's paragraphs together. Disagreement is not sure."""
    if Verdict.SAME in said:
        return Verdict.UNSURE if Verdict.DIFFERENT in said else Verdict.SAME
    return Verdict.DIFFERENT if Verdict.DIFFERENT in said else Verdict.UNSURE


async def _ask(gateway: AiGateway, owner: AccountId, request: AiRequest) -> Comparison:
    """One retry for a broken answer, as when reading a note."""
    try:
        return await gateway.ask(owner, request, Comparison)
    except InvalidAnswerError:
        return await gateway.ask(owner, request, Comparison)
