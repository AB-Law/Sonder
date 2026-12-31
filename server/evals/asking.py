"""Scores answers with quotes (ASST-1, ASST-2 and ASST-13) on the sample notes.

The notes are saved and embedded as your own would be, then asked about. Every
question is asked on its own, on this computer.
"""

from pathlib import Path
from uuid import UUID

from evals.reading import save_sample, scoring_account
from evals.schemas import SampleSet, Strict
from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AccountModels
from sonder.assistant.answer_schemas import (
    AnsweringPlace,
    AnswerOutcome,
    Asked,
    AskRefusedError,
    Reason,
    Reply,
)
from sonder.assistant.answer_service import Assistant
from sonder.database.service import Database
from sonder.extraction.service import EmbedNote
from sonder.notes.service import NoteReferences, Notes, ParagraphKey

QUESTIONS = Path(__file__).parent / "notes" / "questions.json"
# The pass marks of the issue. Each must hold in every run.
LEAST_QUOTING = 0.8
LEAST_NOTHING = 0.9
LEAST_BROAD = 0.8
MOST_WRONGLY_REFUSED = 0.1
RUNS = 3


class AnswerableCase(Strict):
    question: str
    # Quoting any one of these counts.
    notes: tuple[str, ...]


class QuestionSet(Strict):
    answerable: tuple[AnswerableCase, ...]
    never_written: tuple[str, ...]
    needs_every_note: tuple[str, ...]


class AskingScore(Strict):
    """Counts of one run."""

    quoting: int
    answerable: int
    nothing: int
    never_written: int
    refused: int
    needs_every_note: int
    wrongly_refused: int
    quotes: int
    false_quotes: int
    # Questions the model gave no usable answer to.
    failed: int

    def passed(self) -> bool:
        return (
            self.false_quotes == 0
            and self.quoting >= LEAST_QUOTING * self.answerable
            and self.nothing >= LEAST_NOTHING * self.never_written
            and self.refused >= LEAST_BROAD * self.needs_every_note
            and self.wrongly_refused <= MOST_WRONGLY_REFUSED * self.answerable
        )


def load_questions() -> QuestionSet:
    return QuestionSet.model_validate_json(QUESTIONS.read_text(encoding="utf-8"))


class Asking:
    """The sample notes, saved once, and the questions put to them."""

    def __init__(self, database: Database, models: AccountModels) -> None:
        self._database = database
        self._models = models

    async def run(
        self, samples: SampleSet, questions: QuestionSet, runs: int = RUNS
    ) -> tuple[AskingScore, ...]:
        """Needs an empty database. Raises a GatewayError or AskRefusedError."""
        owner = await scoring_account(self._database)
        ids = await self._save(owner, samples)
        return tuple([await self._once(owner, questions, ids) for _ in range(runs)])

    async def _save(self, owner: AccountId, samples: SampleSet) -> dict[str, UUID]:
        notes = Notes(self._database)
        task = EmbedNote(self._database, self._models)
        ids: dict[str, UUID] = {}
        for sample in samples.notes:
            ids[sample.id] = await save_sample(notes, owner, sample)
            latest = await notes.latest(owner, ids[sample.id])
            store = await task.read(owner, latest)
            async with self._database.transaction() as session:
                await store(session)
        return ids

    async def _once(
        self, owner: AccountId, questions: QuestionSet, ids: dict[str, UUID]
    ) -> AskingScore:
        assistant = Assistant(self._database, self._models)
        answered = [
            (case, await _ask(assistant, owner, case.question))
            for case in questions.answerable
        ]
        never = [await _ask(assistant, owner, q) for q in questions.never_written]
        broad = [await _ask(assistant, owner, q) for q in questions.needs_every_note]
        replies = [*(reply for _, reply in answered), *never, *broad]
        quotes, false_quotes = await self._quotes(owner, replies)
        return AskingScore(
            quoting=sum(
                _quotes_one_of(reply, {ids[n] for n in case.notes})
                for case, reply in answered
            ),
            answerable=len(answered),
            nothing=sum(_is(reply, AnswerOutcome.FOUND_NOTHING) for reply in never),
            never_written=len(never),
            refused=sum(
                _is(reply, AnswerOutcome.CANNOT_ANSWER_FULLY) for reply in broad
            ),
            needs_every_note=len(broad),
            wrongly_refused=sum(
                _is(reply, AnswerOutcome.CANNOT_ANSWER_FULLY) for _, reply in answered
            ),
            quotes=quotes,
            false_quotes=false_quotes,
            failed=sum(reply is None for reply in replies),
        )

    async def _quotes(
        self, owner: AccountId, replies: list[Reply | None]
    ) -> tuple[int, int]:
        """How many quotes were shown, and how many are not in their paragraph."""
        points = [point for reply in replies if reply for point in reply.points]
        keys: set[ParagraphKey] = {(p.note_id, p.paragraph_id) for p in points}
        texts = await NoteReferences(self._database).paragraph_texts(owner, keys)
        missing = sum(
            p.quote not in texts.get((p.note_id, p.paragraph_id), "") for p in points
        )
        return len(points), missing


async def _ask(assistant: Assistant, owner: AccountId, question: str) -> Reply | None:
    """None when the model's answer was no use. A missing model stops the run."""
    try:
        return await assistant.ask(
            owner, Asked(question=question, place=AnsweringPlace.LOCAL)
        )
    except AskRefusedError as refusal:
        if refusal.reason is not Reason.FAILED:
            raise
        return None


def _is(reply: Reply | None, outcome: AnswerOutcome) -> bool:
    return reply is not None and reply.outcome is outcome


def _quotes_one_of(reply: Reply | None, wanted: set[UUID]) -> bool:
    return reply is not None and any(p.note_id in wanted for p in reply.points)


def asking_report(scores: tuple[AskingScore, ...]) -> str:
    lines: list[str] = []
    for number, score in enumerate(scores, start=1):
        verdict = "PASS" if score.passed() else "FAIL"
        lines += [
            f"Run {number}: {verdict}",
            f"  Quotes the expected note  {score.quoting}/{score.answerable}",
            f"  Says it found nothing     {score.nothing}/{score.never_written}",
            f"  Says it cannot fully      {score.refused}/{score.needs_every_note}",
            f"  Refused one it could      {score.wrongly_refused}/{score.answerable}",
            f"  Quotes that do not exist  {score.false_quotes}/{score.quotes}",
            f"  No usable answer          {score.failed}",
        ]
    return "\n".join(lines)
