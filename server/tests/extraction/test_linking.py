"""A saved note is read and linked by the worker, against pretend models."""

import asyncio
import json
from collections.abc import Awaitable, Callable
from datetime import date
from pathlib import Path
from uuid import UUID, uuid4

import httpx2
import pytest
from pydantic import SecretStr
from sqlalchemy import text

from sonder.ai_gateway.service import CloudSettings, Company, KeyVault, RunsOn
from sonder.cli import queue_ai
from sonder.extraction.service import AiQueue, NoteTask, note_tasks
from sonder.graph.service import Findings, FoundInNote, Links
from sonder.notes.service import DailyPages, Notes
from sonder.worker.app import run_worker
from tests.accounts_in_database import OWNER
from tests.ai_gateway.pretend_companies import KEYS
from tests.extraction.builders import AT_ONCE, Setup
from tests.extraction.conftest import Work
from tests.notes.builders import change, new_note

pytestmark = pytest.mark.integration

Run = Callable[[Work], None]


class PretendModels:
    """Ollama finds every known word it is sent. The cloud is always busy."""

    def __init__(self, *people: str) -> None:
        self.people = people
        self.off = False
        self.asked: list[str] = []
        self.to_cloud: list[str] = []
        # Run once, while the model is reading a note.
        self.meanwhile: Callable[[], Awaitable[None]] | None = None
        self.transport = httpx2.MockTransport(self._reply)

    async def _reply(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.host != "localhost":
            self.to_cloud.append(request.content.decode())
            return httpx2.Response(529, json={})
        if self.off:
            raise httpx2.ConnectError("off", request=request)
        if request.url.path == "/api/show":
            return httpx2.Response(200, json={})
        if request.url.path == "/api/embed":
            texts = json.loads(request.content)["input"]
            return httpx2.Response(200, json={"embeddings": [[1.0]] * len(texts)})
        task, passages = _asked(request)
        self.asked.append(task)
        if task == "read_note" and (interruption := self.meanwhile):
            self.meanwhile = None
            await interruption()
        answer = self._answer(task, passages)
        reply = {"message": {"role": "assistant", "content": json.dumps(answer)}}
        return httpx2.Response(200, json=reply)

    def _answer(self, task: str, passages: list[str]) -> object:
        if task == "match_name":
            same = len(passages) - 1
            return {"verdicts": ["same"] * same, "reasons": ["Why."] * same}
        items = [
            {"type": "person", "name": name, "quote": name}
            for name in self.people
            if any(name in passage for passage in passages)
        ]
        return {"items": items, "links": []}


def _asked(request: httpx2.Request) -> tuple[str, list[str]]:
    """The task and the passages of one request to Ollama."""
    system, user = json.loads(request.content)["messages"]
    task = system["content"].removeprefix("Task: ").split(".", 1)[0]
    return task, json.loads(user["content"])


class Copy:
    """One running copy of Sonder, with its real task and pretend models."""

    def __init__(self, setup: Setup, models: PretendModels, folder: Path) -> None:
        self.database = setup.database
        self.settings = setup.settings.model_copy(
            update={"secret_file": folder / "ai-keys.key"}
        )
        self.models = models
        self.tasks: tuple[NoteTask, ...] = note_tasks(
            self.database, self.settings, models.transport
        )
        self.queue = AiQueue(self.database, self.tasks, AT_ONCE)

    async def work(self) -> None:
        worker = run_worker(self.settings, wait=False, tasks=self.tasks, timing=AT_ONCE)
        await asyncio.wait_for(worker, 60)

    async def write(self, words: str) -> UUID:
        note = new_note((uuid4(), words))
        await Notes(self.database).create(OWNER, note)
        return note.note_id

    async def rewrite(self, note_id: UUID, words: str) -> None:
        notes = Notes(self.database)
        latest = await notes.latest(OWNER, note_id)
        await notes.save(OWNER, change(latest.version, (uuid4(), words)))

    async def found(self, note_id: UUID) -> FoundInNote:
        return await Findings(self.database).of_note(OWNER, note_id)

    async def job(self, note_id: UUID) -> tuple[str, int]:
        query = text(
            "SELECT status, attempts FROM ai_job "
            "WHERE note_id = :note AND task = 'read_and_link'"
        )
        async with self.database.transaction() as session:
            row = (await session.execute(query, {"note": note_id})).one()
        return row[0], row[1]


Story = Callable[[Copy], Awaitable[None]]


@pytest.fixture
def tell(run: Run, tmp_path: Path) -> Callable[[PretendModels, Story], None]:
    def with_copy(models: PretendModels, story: Story) -> None:
        async def work(setup: Setup) -> None:
            await story(Copy(setup, models, tmp_path))

        run(work)

    return with_copy


Tell = Callable[[PretendModels, Story], None]


def test_a_saved_note_is_read_and_linked(tell: Tell) -> None:
    async def story(copy: Copy) -> None:
        priya = await copy.write("Priya")
        lunch = await copy.write("Lunch with Priya")

        await copy.work()

        [link] = await Links(copy.database).outgoing(OWNER, lunch)
        assert (link.link.to_note_id, link.link.origin) == (priya, "ai")
        assert [m.name for m in (await copy.found(lunch)).mentions] == ["Priya"]
        assert await copy.job(lunch) == ("done", 0)

    tell(PretendModels("Priya"), story)


def test_extr_4_reading_again_makes_no_second_item_or_link(tell: Tell) -> None:
    async def story(copy: Copy) -> None:
        await copy.write("Noor")
        walk = await copy.write("A walk with Noor")
        await copy.work()
        first = await copy.found(walk)

        await copy.rewrite(walk, "A long walk with Noor")
        await copy.queue.note_saved(OWNER, walk)
        await copy.work()

        again = await copy.found(walk)
        assert [m.entity_id for m in again.mentions] == [
            m.entity_id for m in first.mentions
        ]
        assert [x.link.id for x in again.links] == [x.link.id for x in first.links]
        assert len(again.mentions) == len(again.links) == 1

    tell(PretendModels("Noor"), story)


def test_extr_3_an_edit_while_reading_drops_the_old_result(tell: Tell) -> None:
    models = PretendModels("Ada", "Grace")

    async def story(copy: Copy) -> None:
        note = await copy.write("Tea with Ada")

        async def edit() -> None:
            await copy.rewrite(note, "Tea with Grace")

        models.meanwhile = edit
        await copy.work()

        assert [m.name for m in (await copy.found(note)).mentions] == ["Grace"]
        # The overtaken reading is not counted as a failure.
        assert await copy.job(note) == ("done", 0)

    tell(models, story)


def test_save_5_with_the_model_off_a_save_asks_nothing(tell: Tell) -> None:
    models = PretendModels("Ines")
    models.off = True

    async def story(copy: Copy) -> None:
        note = await copy.write("Ines called")
        assert models.asked == []

        await copy.queue.note_saved(OWNER, note)
        key_query = text(
            "SELECT ticket FROM ai_job WHERE note_id = :note AND task = 'read_and_link'"
        )
        async with copy.database.transaction() as session:
            assert await session.scalar(key_query, {"note": note}) == 1

        await copy.work()

        assert await copy.job(note) == ("waiting", 0)
        assert (await copy.found(note)).mentions == ()

    tell(models, story)


def test_a_journal_page_never_reaches_the_cloud(tell: Tell) -> None:
    models = PretendModels()

    async def story(copy: Copy) -> None:
        cloud = CloudSettings(copy.database, KeyVault(copy.settings.secret_file))
        key = SecretStr(KEYS[Company.ANTHROPIC])
        await cloud.save_key(OWNER, Company.ANTHROPIC, key)
        await cloud.set_runs_on(OWNER, RunsOn.CLOUD)
        pages = DailyPages(copy.database)
        page = await pages.page(OWNER, date(2026, 1, 2))
        await copy.rewrite(page.note.version.note_id, "A private worry")
        await copy.write("A story idea")

        await copy.work()

        assert "A story idea" in "".join(models.to_cloud)
        assert "A private worry" not in "".join(models.to_cloud)
        assert await copy.job(page.note.version.note_id) == ("done", 0)

    tell(models, story)


def test_the_command_queues_notes_written_before_the_task(
    tell: Tell, capsys: pytest.CaptureFixture[str]
) -> None:
    async def story(copy: Copy) -> None:
        note = await copy.write("An old note")

        email = f"{OWNER}@example.com"
        assert await asyncio.to_thread(queue_ai.run, copy.settings, email) == 0

        assert "Looked at 1 notes" in capsys.readouterr().out
        assert await copy.job(note) == ("waiting", 0)

    tell(PretendModels(), story)
