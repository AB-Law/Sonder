"""AI-19: related notes, found by the whole task against pretend models."""

import json
from collections.abc import Callable
from datetime import date
from uuid import UUID, uuid4

import httpx2
import pytest
from pydantic import SecretStr
from sqlalchemy import text

from sonder.ai_gateway.service import CloudSettings, Company, KeyVault
from sonder.extraction.related_candidates import MOST_COMPARED
from sonder.extraction.service import AiQueue, RelateNotes, note_tasks
from sonder.graph.related_service import RelatedNote, RelatedNotes
from sonder.graph.service import Findings, Links
from sonder.notes.service import (
    DailyPages,
    NewNoteType,
    NotePrivacy,
    Notes,
    NoteTypes,
    PrivacySetting,
)
from sonder.worker.app import run_worker
from tests.accounts_in_database import OTHER, OWNER
from tests.ai_gateway.pretend_companies import KEYS
from tests.extraction.builders import AT_ONCE, Setup
from tests.extraction.conftest import Work
from tests.notes.builders import change, new_note

pytestmark = pytest.mark.integration

Run = Callable[[Work], None]

JOURNAL = "My ambition kept me awake again last night."
STORY = "Her ambition was larger than the house she grew up in."
BOOK = "The author calls ambition a debt you pay to yourself."
CLOUD_MODEL = "claude-haiku-5-5"


class PretendModels:
    """Every paragraph is close to every other. Two connect on "ambition"."""

    def __init__(self) -> None:
        self.off = False
        self.connects = True
        self.local: list[list[str]] = []
        self.to_cloud: list[str] = []
        self.transport = httpx2.MockTransport(self._reply)

    async def _reply(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.host != "localhost":
            self.to_cloud.append(request.content.decode())
            return httpx2.Response(529, json={})
        if request.url.path == "/api/show":
            return httpx2.Response(200, json={})
        if request.url.path == "/api/embed":
            texts = json.loads(request.content)["input"]
            return httpx2.Response(200, json={"embeddings": [[1.0]] * len(texts)})
        if self.off:
            raise httpx2.ConnectError("off", request=request)
        _, user = json.loads(request.content)["messages"]
        passages = json.loads(user["content"])
        self.local.append(passages)
        yes = self.connects and all("ambition" in words for words in passages)
        answer = {
            "connected": yes,
            "reason": "Both are about ambition." if yes else "",
            "first_quote": "ambition",
            "second_quote": "ambition",
        }
        reply = {"message": {"role": "assistant", "content": json.dumps(answer)}}
        return httpx2.Response(200, json=reply)


async def _work(setup: Setup, models: PretendModels) -> None:
    worker = run_worker(
        setup.settings,
        wait=False,
        tasks=_tasks(setup, models),
        timing=AT_ONCE,
    )
    await worker


def _tasks(setup: Setup, models: PretendModels) -> list[RelateNotes]:
    every = note_tasks(setup.database, setup.settings, models.transport)
    return [task for task in every if isinstance(task, RelateNotes)]


async def _typed(setup: Setup, kind: str, words: str) -> UUID:
    """A note of a type of its own, saved and queued."""
    types = NoteTypes(setup.database)
    named = next((x for x in await types.all(OWNER) if x.name == kind), None)
    if named is None:
        named = await types.create(
            OWNER, NewNoteType(type_id=uuid4(), name=kind, fields=())
        )
    note = new_note((uuid4(), words))
    await Notes(setup.database).create(OWNER, note)
    await types.set_type(OWNER, note.note_id, named.id)
    return note.note_id


async def _plain(setup: Setup, words: str) -> UUID:
    note = new_note((uuid4(), words))
    await Notes(setup.database).create(OWNER, note)
    return note.note_id


async def _journal(setup: Setup, words: str, day: int = 1) -> UUID:
    page = await DailyPages(setup.database).page(OWNER, date(2026, 1, day))
    version = page.note.version
    await Notes(setup.database).save(OWNER, change(version, (uuid4(), words)))
    return version.note_id


async def _related(setup: Setup, note_id: UUID) -> dict[UUID, RelatedNote]:
    found = await RelatedNotes(setup.database).of_note(OWNER, note_id)
    return {one.note_id: one for one in found}


async def _queue_and_work(setup: Setup, models: PretendModels, *note_ids: UUID) -> None:
    queue = AiQueue(setup.database, _tasks(setup, models), AT_ONCE)
    for note_id in note_ids:
        await queue.note_saved(OWNER, note_id)
    # The numbers each note keeps for search, which the comparing goes by.
    every = note_tasks(setup.database, setup.settings, models.transport)
    for task in every:
        if task.name != "embed_note":
            continue
        for note_id in note_ids:
            store = await task.read(
                OWNER, await Notes(setup.database).latest(OWNER, note_id)
            )
            async with setup.database.transaction() as session:
                await store(session)
    await _work(setup, models)


async def _rewrite(setup: Setup, note_id: UUID, words: str) -> None:
    note = await Notes(setup.database).latest(OWNER, note_id)
    await Notes(setup.database).save(
        OWNER, change(note.version, (note.paragraphs[0].id, words))
    )


async def _cloud_key(setup: Setup) -> None:
    vault = KeyVault(setup.settings.secret_file)
    cloud = CloudSettings(setup.database, vault)
    await cloud.save_key(OWNER, Company.ANTHROPIC, SecretStr(KEYS[Company.ANTHROPIC]))


@pytest.fixture(autouse=True)
def _no_saved_key(run: Run) -> None:
    async def forget(setup: Setup) -> None:
        async with setup.database.transaction() as session:
            await session.execute(
                text("TRUNCATE ai_key, ai_setting, note_type, decision CASCADE")
            )

    run(forget)


def test_a_journal_a_story_and_a_book_note_are_all_connected(run: Run) -> None:
    async def work(setup: Setup) -> None:
        models = PretendModels()
        journal = await _journal(setup, JOURNAL)
        story = await _typed(setup, "Story", STORY)
        book = await _typed(setup, "Book", BOOK)

        await _queue_and_work(setup, models, journal, story, book)

        assert set(await _related(setup, journal)) == {story, book}
        assert set(await _related(setup, story)) == {journal, book}
        one = (await _related(setup, book))[journal]
        assert one.reason == "Both are about ambition."
        assert (one.here.quote, one.there.quote) == ("ambition", "ambition")

    run(work)


def test_priv_2_a_journal_and_a_cloud_story_are_compared_on_this_computer(
    run: Run,
) -> None:
    async def work(setup: Setup) -> None:
        await _cloud_key(setup)
        models = PretendModels()
        journal = await _journal(setup, JOURNAL)
        story = await _typed(setup, "Story", STORY)

        await _queue_and_work(setup, models, journal, story)

        assert models.to_cloud == []
        assert sorted(models.local[0]) == sorted([JOURNAL, STORY])
        # The reason is as private as the journal page.
        assert (await _related(setup, story))[journal].level == "local_only"

    run(work)


def test_two_notes_the_cloud_may_read_are_compared_there(run: Run) -> None:
    async def work(setup: Setup) -> None:
        await _cloud_key(setup)
        models = PretendModels()
        story = await _typed(setup, "Story", STORY)
        book = await _typed(setup, "Book", BOOK)

        await _queue_and_work(setup, models, story, book)

        assert models.to_cloud
        assert models.local == []

    run(work)


def test_a_rejected_pair_stays_rejected(run: Run) -> None:
    async def work(setup: Setup) -> None:
        models = PretendModels()
        story = await _typed(setup, "Story", STORY)
        book = await _typed(setup, "Book", BOOK)
        await _queue_and_work(setup, models, story, book)
        link = (await _related(setup, book))[story]

        await Links(setup.database).remove(OWNER, link.link_id)
        asked = len(models.local)
        await _rewrite(setup, story, STORY + " It still is.")
        await _rewrite(setup, book, BOOK + " Twice.")
        await _queue_and_work(setup, models, story, book)

        assert await _related(setup, story) == {}
        assert len(models.local) == asked

    run(work)


def test_a_link_stays_while_its_words_do_and_goes_with_them(run: Run) -> None:
    async def work(setup: Setup) -> None:
        models = PretendModels()
        story = await _typed(setup, "Story", STORY)
        book = await _typed(setup, "Book", BOOK)
        await _queue_and_work(setup, models, story, book)
        first = (await _related(setup, story))[book]
        asked = len(models.local)

        await _rewrite(setup, story, STORY + " It still is.")
        await _queue_and_work(setup, models, story)
        assert (await _related(setup, story))[book].link_id == first.link_id
        assert len(models.local) == asked

        await _rewrite(setup, book, "The author writes about gardens instead now.")
        # Hidden at once, and removed when the note is next compared.
        assert await _related(setup, story) == {}
        await _queue_and_work(setup, models, book)
        assert await Links(setup.database).outgoing(OWNER, story) == ()
        assert await Links(setup.database).outgoing(OWNER, book) == ()

    run(work)


def test_two_journal_pages_are_connected(run: Run) -> None:
    async def work(setup: Setup) -> None:
        models = PretendModels()
        first = await _journal(setup, JOURNAL, 1)
        later = await _journal(setup, "Ambition again: my ambition will not rest.", 2)

        await _queue_and_work(setup, models, first, later)

        assert set(await _related(setup, first)) == {later}

    run(work)


def test_two_plain_notes_are_connected(run: Run) -> None:
    async def work(setup: Setup) -> None:
        models = PretendModels()
        one = await _plain(setup, STORY)
        other = await _plain(setup, BOOK)

        await _queue_and_work(setup, models, one, other)

        assert set(await _related(setup, one)) == {other}

    run(work)


def test_the_closest_are_compared_first_when_there_are_too_many(run: Run) -> None:
    async def work(setup: Setup) -> None:
        models = PretendModels()
        models.connects = False
        others = [
            await _typed(setup, "Book", f"{BOOK} Part {part}.")
            for part in range(MOST_COMPARED + 1)
        ]
        twin = await _typed(setup, "Story", STORY + " Again.")
        story = await _typed(setup, "Story", STORY)
        await _queue_and_work(setup, models, *others, twin, story)
        models.local.clear()

        await _rewrite(setup, story, STORY + " Again.")
        await _queue_and_work(setup, models, story)

        assert len(models.local) == MOST_COMPARED
        assert BOOK not in models.local[0]

    run(work)


def test_a_no_ai_note_is_left_out(run: Run) -> None:
    async def work(setup: Setup) -> None:
        models = PretendModels()
        story = await _typed(setup, "Story", STORY)
        secret = await _typed(setup, "Book", BOOK)
        await NotePrivacy(setup.database).choose(OWNER, secret, PrivacySetting.NO_AI)

        await _queue_and_work(setup, models, story, secret)

        assert models.local == []
        assert await _related(setup, story) == {}

    run(work)


def test_an_answer_of_no_makes_no_link(run: Run) -> None:
    async def work(setup: Setup) -> None:
        models = PretendModels()
        models.connects = False
        story = await _typed(setup, "Story", STORY)
        book = await _typed(setup, "Book", BOOK)

        await _queue_and_work(setup, models, story, book)

        assert models.local
        assert await _related(setup, story) == {}

    run(work)


def test_a_related_note_is_not_listed_with_what_reading_found(run: Run) -> None:
    async def work(setup: Setup) -> None:
        models = PretendModels()
        story = await _typed(setup, "Story", STORY)
        book = await _typed(setup, "Book", BOOK)
        await _queue_and_work(setup, models, story, book)

        for note_id in (story, book):
            found = await Findings(setup.database).of_note(OWNER, note_id)
            assert found.links == ()

    run(work)


def test_another_account_sees_nothing(run: Run) -> None:
    async def work(setup: Setup) -> None:
        models = PretendModels()
        story = await _typed(setup, "Story", STORY)
        book = await _typed(setup, "Book", BOOK)
        await _queue_and_work(setup, models, story, book)

        related = RelatedNotes(setup.database)
        assert await related.of_note(OTHER, story) == ()
        assert (await related.compared(OTHER, story)).known == frozenset()

    run(work)
