"""What is kept of each paragraph's meaning, through the real queue."""

import json
from collections.abc import Callable
from uuid import UUID, uuid4

import httpx2
import pytest
from sqlalchemy import text

from sonder.ai_gateway.service import EMBEDDING_MODEL, AccountModels
from sonder.extraction.service import AiQueue, EmbedNote
from sonder.library.service import NoteDeletion
from sonder.notes.service import NewNote, Notes
from sonder.search.service import Meanings
from sonder.worker.app import run_worker
from tests.accounts_in_database import OTHER, OWNER
from tests.extraction.builders import AT_ONCE, Setup
from tests.extraction.conftest import Work
from tests.notes.builders import change, new_note

pytestmark = pytest.mark.integration

Run = Callable[[Work], None]


class Copy:
    """A worker with only the embedding task, and a pretend Ollama."""

    def __init__(self, setup: Setup) -> None:
        self.setup = setup
        self.sent: list[str] = []
        transport = httpx2.MockTransport(self._reply)
        models = AccountModels(setup.database, setup.settings, transport)
        self.task = EmbedNote(setup.database, models)
        self.queue = AiQueue(setup.database, [self.task], AT_ONCE)

    async def _reply(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/api/show":
            return httpx2.Response(200, json={})
        texts = [str(words) for words in json.loads(request.content)["input"]]
        self.sent.extend(texts)
        numbers = [[float(len(words)), 1.0] for words in texts]
        return httpx2.Response(200, json={"embeddings": numbers})

    async def work(self) -> None:
        await run_worker(
            self.setup.settings, wait=False, tasks=[self.task], timing=AT_ONCE
        )

    async def write(self, *lines: str) -> NewNote:
        note = new_note(*((uuid4(), line) for line in lines))
        await Notes(self.setup.database).create(OWNER, note)
        await self.queue.note_saved(OWNER, note.note_id)
        return note

    async def rewrite(self, note_id: UUID, *lines: tuple[UUID, str]) -> None:
        notes = Notes(self.setup.database)
        latest = await notes.latest(OWNER, note_id)
        await notes.save(OWNER, change(latest.version, *lines))
        await self.queue.note_saved(OWNER, note_id)

    async def lengths(self, note_id: UUID) -> list[float]:
        """The first number of each kept paragraph, which is its length."""
        kept = await Meanings(self.setup.database).of_note(OWNER, note_id)
        return sorted(numbers[0] for numbers in kept.values())


def test_each_paragraph_with_words_is_kept_for_its_owner_only(run: Run) -> None:
    async def work(setup: Setup) -> None:
        copy = Copy(setup)
        note = await copy.write("ambition", "", "rain")

        await copy.work()

        assert await copy.lengths(note.note_id) == [4, 8]
        assert await Meanings(setup.database).of_note(OTHER, note.note_id) == {}
        async with setup.database.transaction() as session:
            await Meanings(setup.database).forget_in(session, OTHER, note.note_id)
        assert await copy.lengths(note.note_id) == [4, 8]

    run(work)


def test_an_edit_replaces_them_and_a_removed_paragraph_goes(run: Run) -> None:
    async def work(setup: Setup) -> None:
        copy = Copy(setup)
        note = await copy.write("ambition", "rain")
        await copy.work()

        await copy.rewrite(note.note_id, (uuid4(), "a new thought"))
        await copy.work()

        assert await copy.lengths(note.note_id) == [13]

    run(work)


def test_no_ai_removes_them_until_ai_is_allowed_again(run: Run) -> None:
    async def work(setup: Setup) -> None:
        copy = Copy(setup)
        note = await copy.write("ambition")
        await copy.work()

        await setup.choose(note.note_id, "no_ai")
        await copy.queue.privacy_changed(OWNER, note.note_id)
        await copy.work()
        assert await copy.lengths(note.note_id) == []

        await setup.choose(note.note_id, "default")
        await copy.queue.privacy_changed(OWNER, note.note_id)
        await copy.work()
        assert await copy.lengths(note.note_id) == [8]

    run(work)


def test_a_paragraph_linking_to_a_no_ai_note_is_never_sent(run: Run) -> None:
    async def work(setup: Setup) -> None:
        copy = Copy(setup)
        hidden = await copy.write("Hidden")
        await setup.choose(hidden.note_id, "no_ai")
        note = new_note((uuid4(), "rain"))
        link = {"type": "noteLink", "attrs": {"noteId": str(hidden.note_id)}}
        linking = {
            "type": "paragraph",
            "attrs": {"id": str(uuid4())},
            "content": [{"type": "text", "text": "See "}, link],
        }
        content = {"type": "doc", "content": [*_blocks(note), linking]}
        note = note.model_copy(update={"content": content})
        await Notes(setup.database).create(OWNER, note)
        await copy.queue.note_saved(OWNER, note.note_id)

        await copy.work()

        assert copy.sent == ["rain"]
        assert await copy.lengths(note.note_id) == [4]

    run(work)


def _blocks(note: NewNote) -> list[object]:
    blocks = note.content["content"]
    assert isinstance(blocks, list)
    return list(blocks)


def test_the_worker_fills_in_notes_written_before(run: Run) -> None:
    async def work(setup: Setup) -> None:
        copy = Copy(setup)
        note = new_note((uuid4(), "ambition"))
        await Notes(setup.database).create(OWNER, note)
        async with setup.database.transaction() as session:
            await session.execute(text("TRUNCATE procrastinate_jobs CASCADE"))

        await copy.work()

        assert await copy.lengths(note.note_id) == [8]
        await copy.work()
        assert copy.sent == ["ambition"]

    run(work)


def test_numbers_from_another_model_are_made_again(run: Run) -> None:
    async def work(setup: Setup) -> None:
        copy = Copy(setup)
        await copy.write("ambition")
        await copy.work()
        async with setup.database.transaction() as session:
            await session.execute(text("UPDATE passage_embedding SET model = 'old'"))

        await copy.work()

        async with setup.database.transaction() as session:
            models = await session.scalars(text("SELECT model FROM passage_embedding"))
            assert list(models) == [EMBEDDING_MODEL]
        assert copy.sent == ["ambition", "ambition"]

    run(work)


def test_hist_2_deleting_a_note_removes_them(run: Run) -> None:
    async def work(setup: Setup) -> None:
        copy = Copy(setup)
        note = await copy.write("ambition")
        await copy.work()

        await NoteDeletion(setup.database).delete(OWNER, note.note_id)

        async with setup.database.transaction() as session:
            count = text("SELECT count(*) FROM passage_embedding")
            assert await session.scalar(count) == 0

    run(work)
