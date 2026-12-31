"""Scores finding contradictions between canon notes (STOR-6), on made-up scenes.

`make eval MODEL=contradictions`. Each pair is two canon scenes of one story of
its own, checked as yours would be, on this computer. The pass mark is this
score's own: the issue names none.
"""

import asyncio
import sys
from pathlib import Path
from uuid import UUID, uuid4

from pydantic import JsonValue

from evals.reading import scoring_account
from evals.schemas import Strict
from evals.throwaway import empty_database, migrate
from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import GatewayError, InvalidAnswerError
from sonder.database.service import Database
from sonder.extraction.service import NoteTask, note_tasks
from sonder.graph.contradiction_service import Contradictions
from sonder.graph.service import linked_outside
from sonder.notes.service import NewNote, Notes
from sonder.settings import Settings
from sonder.spaces.canon_service import CanonNotes
from sonder.spaces.service import (
    NewSpace,
    NoteStatus,
    Spaces,
    StatusChange,
    Statuses,
    Switches,
    TemplateName,
)

PAIRS = Path(__file__).parent / "canon_scenes" / "pairs.json"
# Both must hold in every run: clashes found, and scenes wrongly flagged.
LEAST_FOUND = 0.8
MOST_FALSE = 0.2
RUNS = 3
# Keeping what a scene means, then holding it against the other.
_TASKS = ("embed_note", "find_contradictions")


class Pair(Strict):
    clashes: bool
    first: str
    second: str


class PairSet(Strict):
    pairs: tuple[Pair, ...]


class ClashScore(Strict):
    """Counts of one run."""

    found: int
    clashing: int
    false_alarms: int
    consistent: int

    def passed(self) -> bool:
        enough = self.found >= LEAST_FOUND * self.clashing
        return enough and self.false_alarms <= MOST_FALSE * self.consistent


def load_pairs() -> PairSet:
    return PairSet.model_validate_json(PAIRS.read_text(encoding="utf-8"))


class ClashScoring:
    """Each pair in a story of its own. Needs an empty database."""

    def __init__(self, database: Database, tasks: tuple[NoteTask, ...]) -> None:
        self._database = database
        self._notes = Notes(database)
        self._spaces = Spaces(database, linked_outside)
        by_name = {task.name: task for task in tasks}
        self._tasks = tuple(by_name[name] for name in _TASKS)

    async def run(self, pairs: PairSet) -> ClashScore:
        """Raises a GatewayError if a model cannot be asked."""
        owner = await scoring_account(self._database)
        flagged = [await self._flagged(owner, pair) for pair in pairs.pairs]
        results = tuple(zip(pairs.pairs, flagged, strict=True))
        clashing = sum(pair.clashes for pair in pairs.pairs)
        return ClashScore(
            found=sum(pair.clashes and said for pair, said in results),
            clashing=clashing,
            false_alarms=sum(said and not pair.clashes for pair, said in results),
            consistent=len(pairs.pairs) - clashing,
        )

    async def _flagged(self, owner: AccountId, pair: Pair) -> bool:
        story = NewSpace(id=uuid4(), name="Story", template=TemplateName.STORY)
        await self._spaces.create(owner, story)
        await self._spaces.switch(
            owner, story.id, Switches(status=True, timeline=False)
        )
        first = await self._write(owner, story.id, pair.first)
        second = await self._write(owner, story.id, pair.second)
        for note_id in (first, second):
            await self._read(owner, note_id)
        beside = await CanonNotes(self._database).beside(owner, second)
        found = await Contradictions(self._database).of_note(owner, second, beside)
        return bool(found)

    async def _write(self, owner: AccountId, space_id: UUID, words: str) -> UUID:
        """A canon note of the story."""
        note = NewNote(note_id=uuid4(), version_id=uuid4(), content=_document(words))
        await self._notes.create(owner, note)
        await self._spaces.add_note(owner, space_id, note.note_id)
        canon = StatusChange(status=NoteStatus.CANON)
        await Statuses(self._database).set(owner, space_id, note.note_id, canon)
        return note.note_id

    async def _read(self, owner: AccountId, note_id: UUID) -> None:
        """An answer that is broken twice leaves the scene with nothing found."""
        note = await self._notes.latest(owner, note_id)
        try:
            for task in self._tasks:
                store = await task.read(owner, note)
                async with self._database.transaction() as session:
                    await store(session)
        except InvalidAnswerError:
            return


def _document(words: str) -> dict[str, JsonValue]:
    paragraph: dict[str, JsonValue] = {
        "type": "paragraph",
        "attrs": {"id": str(uuid4())},
        "content": [{"type": "text", "text": words}],
    }
    return {"type": "doc", "content": [paragraph]}


def clashes_report(scores: tuple[ClashScore, ...]) -> str:
    lines: list[str] = []
    for number, score in enumerate(scores, start=1):
        lines += [
            f"Run {number}: {'PASS' if score.passed() else 'FAIL'}",
            f"  Contradictions found  {score.found}/{score.clashing}",
            f"  False alarms          {score.false_alarms}/{score.consistent}",
        ]
    return "\n".join(lines)


async def _run_once(settings: Settings) -> ClashScore:
    database = Database(settings.database_url)
    try:
        tasks = note_tasks(database, settings)
        return await ClashScoring(database, tasks).run(load_pairs())
    finally:
        await database.close()


def score_contradictions() -> int:
    """0 when every run passes, 1 when not, 2 when the model cannot be asked."""
    scores: list[ClashScore] = []
    try:
        for _ in range(RUNS):
            with empty_database() as settings:
                migrate(settings)
                # The model's address comes from your own settings.
                yours = Settings(database_url=settings.database_url)
                # The database driver cannot use the loop Windows picks by itself.
                scores.append(
                    asyncio.run(
                        _run_once(yours), loop_factory=asyncio.SelectorEventLoop
                    )
                )
    except GatewayError as error:
        print(f"Could not score the contradictions: {error}", file=sys.stderr)
        return 2
    print(clashes_report(tuple(scores)))
    return 0 if all(score.passed() for score in scores) else 1
