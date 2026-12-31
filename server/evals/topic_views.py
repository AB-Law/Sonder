"""Scores views on one topic, by date (CLAM-1), on made-up pairs of journal pages.

Each pair is two opposite views a year apart. The pages are read and looked
through for views as yours would be, on this computer, then the topic's views
are listed. No view carries a mark of being wrong, so only the two days and the
quotes are counted.
"""

import asyncio
import sys
from datetime import date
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
from sonder.graph.topic_view_service import DatedView, TopicViews
from sonder.notes.service import Change, DailyPages, NewNote, NoteReferences, Notes
from sonder.settings import Settings

PAIRS = Path(__file__).parent / "stated_views" / "pairs.json"
# The pass mark of the issue. It must hold in every run.
LEAST_FOUND = 0.8
RUNS = 3
# Reading a page, then looking through it for views.
_TASKS = ("read_and_link", "find_views")


class Said(Strict):
    day: date
    text: str


class Pair(Strict):
    topic: str
    first: Said
    second: Said


class PairSet(Strict):
    pairs: tuple[Pair, ...]


class ViewScore(Strict):
    """Counts of one run."""

    found: int
    pairs: int
    quotes: int
    false_quotes: int

    def passed(self) -> bool:
        return self.false_quotes == 0 and self.found >= LEAST_FOUND * self.pairs


def load_pairs() -> PairSet:
    return PairSet.model_validate_json(PAIRS.read_text(encoding="utf-8"))


class ViewScoring:
    """The pairs, written as your own notes would be. Needs an empty database."""

    def __init__(self, database: Database, tasks: tuple[NoteTask, ...]) -> None:
        self._database = database
        self._notes = Notes(database)
        by_name = {task.name: task for task in tasks}
        self._tasks = tuple(by_name[name] for name in _TASKS)

    async def run(self, pairs: PairSet) -> ViewScore:
        """Raises a GatewayError if a model cannot be asked."""
        owner = await scoring_account(self._database)
        topics = [await self._write(owner, pair) for pair in pairs.pairs]
        listing = TopicViews(self._database)
        found = quotes = false_quotes = 0
        for pair, topic in zip(pairs.pairs, topics, strict=True):
            views = await listing.of_note(owner, topic)
            days = {view.day for view in views}
            found += {pair.first.day, pair.second.day} <= days
            quotes += len(views)
            false_quotes += await self._missing(owner, views)
        return ViewScore(
            found=found,
            pairs=len(pairs.pairs),
            quotes=quotes,
            false_quotes=false_quotes,
        )

    async def _write(self, owner: AccountId, pair: Pair) -> UUID:
        """The topic's note, and a journal page for each view. Gives the topic."""
        topic = NewNote(
            note_id=uuid4(), version_id=uuid4(), content=_document(pair.topic)
        )
        await self._notes.create(owner, topic)
        for said in (pair.first, pair.second):
            page = await DailyPages(self._database).page(owner, said.day)
            version = page.note.version
            change = Change(
                note_id=version.note_id,
                version_id=uuid4(),
                based_on_id=version.id,
                content=_document(said.text),
            )
            await self._notes.save(owner, change)
            await self._read(owner, version.note_id)
        return topic.note_id

    async def _read(self, owner: AccountId, note_id: UUID) -> None:
        """An answer that is broken twice leaves the page with nothing found."""
        note = await self._notes.latest(owner, note_id)
        try:
            for task in self._tasks:
                store = await task.read(owner, note)
                async with self._database.transaction() as session:
                    await store(session)
        except InvalidAnswerError:
            return

    async def _missing(self, owner: AccountId, views: tuple[DatedView, ...]) -> int:
        """How many shown quotes are not in their paragraph."""
        keys = {(view.note_id, view.passage_id) for view in views}
        texts = await NoteReferences(self._database).paragraph_texts(owner, keys)
        return sum(
            view.quote not in texts.get((view.note_id, view.passage_id), "")
            for view in views
        )


def _document(words: str) -> dict[str, JsonValue]:
    paragraph: dict[str, JsonValue] = {
        "type": "paragraph",
        "attrs": {"id": str(uuid4())},
        "content": [{"type": "text", "text": words}],
    }
    return {"type": "doc", "content": [paragraph]}


def views_report(scores: tuple[ViewScore, ...]) -> str:
    lines: list[str] = []
    for number, score in enumerate(scores, start=1):
        lines += [
            f"Run {number}: {'PASS' if score.passed() else 'FAIL'}",
            f"  Both views, with their days  {score.found}/{score.pairs}",
            f"  Quotes that do not exist     {score.false_quotes}/{score.quotes}",
        ]
    return "\n".join(lines)


async def _run_once(settings: Settings) -> ViewScore:
    database = Database(settings.database_url)
    try:
        tasks = note_tasks(database, settings)
        return await ViewScoring(database, tasks).run(load_pairs())
    finally:
        await database.close()


def score_topic_views() -> int:
    """0 when every run passes, 1 when not, 2 when the model cannot be asked."""
    scores: list[ViewScore] = []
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
        print(f"Could not score the views: {error}", file=sys.stderr)
        return 2
    print(views_report(tuple(scores)))
    return 0 if all(score.passed() for score in scores) else 1
