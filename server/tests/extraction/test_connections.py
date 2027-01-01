"""ME-1: connections for the "Me" page, against pretend models."""

from collections.abc import Awaitable, Callable
from datetime import date
from pathlib import Path
from uuid import UUID, uuid4

import httpx2
import pytest
from pydantic import SecretStr
from sqlalchemy import text

from sonder.ai_gateway.service import CloudSettings, Company, KeyVault, RunsOn
from sonder.extraction.connection_state_service import ConnectionStates
from sonder.extraction.rebuild_service import Choice
from sonder.graph.connection_service import (
    Connection,
    ConnectionNotFoundError,
    Connections,
    ConnectionState,
)
from sonder.graph.connection_service import ConnectionChoice as Answer
from sonder.graph.related_service import NewRelated, Quoted, RelatedNotes
from sonder.graph.service import Links, NewLink, linked_outside, read_graph_archive
from sonder.library.service import NoteDeletion
from sonder.notes.service import (
    DailyPages,
    NotePrivacy,
    Notes,
    PrivacySetting,
)
from sonder.spaces.service import NewSpace, Spaces, TemplateName
from tests.accounts_in_database import OTHER, OWNER
from tests.ai_gateway.pretend_companies import KEYS
from tests.extraction.builders import Setup
from tests.extraction.conftest import Work
from tests.extraction.test_linking import PretendModels
from tests.extraction.test_rebuild import Again
from tests.notes.builders import change

pytestmark = pytest.mark.integration

Run = Callable[[Work], None]

WORRY = "I keep putting off the Leeds move."
AGAIN = "Boxes for the Leeds move are still empty."
REASON = "Both are about the Leeds move."
CLOUD_MODEL = "claude-haiku-5-5"


class Noticing(PretendModels):
    """Every note mentions Leeds. Two passages connect on it, unless told not to."""

    def __init__(self) -> None:
        super().__init__("Leeds")
        self.connects = True
        self.off_for_connections = False
        self.compared: list[list[str]] = []

    def _answer(self, task: str, passages: list[str]) -> object:
        if task != "find_connections":
            return super()._answer(task, passages)
        if self.off_for_connections:
            raise httpx2.ConnectError("off")
        self.compared.append(passages)
        yes = self.connects and all("Leeds" in words for words in passages)
        return {
            "connected": yes,
            "reason": REASON if yes else "",
            "first_quote": "Leeds",
            "second_quote": "Leeds",
        }


Story = Callable[[Again, Noticing], Awaitable[None]]
Tell = Callable[[Story], None]


@pytest.fixture
def tell(run: Run, tmp_path: Path) -> Tell:
    def with_copy(story: Story) -> None:
        async def work(setup: Setup) -> None:
            async with setup.database.transaction() as session:
                for table in ("ai_set", "entity", "decision", "ai_key", "space"):
                    await session.execute(text(f"TRUNCATE {table} CASCADE"))
            models = Noticing()
            await story(Again(setup, models, tmp_path), models)

        run(work)

    return with_copy


async def listed(copy: Again) -> tuple[Connection, ...]:
    return await Connections(copy.database).listed(OWNER)


async def two_notes(copy: Again) -> tuple[UUID, UUID]:
    one, other = await copy.write(WORRY), await copy.write(AGAIN)
    await copy.work()
    return one, other


async def save_again(copy: Again, *notes: UUID) -> None:
    """A new paragraph after the first, then the AI work that follows."""
    store = Notes(copy.database)
    for note_id in notes:
        latest = await store.latest(OWNER, note_id)
        first = latest.paragraphs[0]
        words = (first.id, first.text)
        added = (uuid4(), "Still thinking about it.")
        await store.save(OWNER, change(latest.version, words, added))
        await copy.queue.note_saved(OWNER, note_id)
    await copy.work()


def test_self_1_two_unlinked_notes_are_suggested_once_with_a_quote_each(
    tell: Tell,
) -> None:
    async def story(copy: Again, models: Noticing) -> None:
        one, other = await two_notes(copy)

        await save_again(copy, one, other)

        [found] = await listed(copy)
        assert (found.state, found.reason) == (ConnectionState.SUGGESTED, REASON)
        assert {n.note_id for n in found.notes} == {one, other}
        assert [n.quote for n in found.notes] == ["Leeds", "Leeds"]
        assert len(models.compared) == 1

    tell(story)


def test_a_related_note_leads_to_a_connection(tell: Tell) -> None:
    async def story(copy: Again, models: Noticing) -> None:
        models.people = ()
        one, other = await two_notes(copy)
        assert await listed(copy) == ()
        store = Notes(copy.database)
        here = (await store.latest(OWNER, one)).paragraphs[0].id
        there = (await store.latest(OWNER, other)).paragraphs[0].id
        related = NewRelated(
            to_note_id=other,
            reason="Why.",
            here=Quoted(passage_id=here, quote="Leeds"),
            there=Quoted(passage_id=there, quote="Leeds"),
        )
        async with copy.database.transaction() as session:
            await RelatedNotes(copy.database).store_in(
                session, OWNER, one, (related,), frozenset()
            )

        await save_again(copy, one)

        assert len(await listed(copy)) == 1

    tell(story)


def test_notes_you_linked_are_not_suggested(tell: Tell) -> None:
    async def story(copy: Again, models: Noticing) -> None:
        one, other = await copy.write(WORRY), await copy.write(AGAIN)
        link = NewLink(link_id=uuid4(), from_note_id=one, to_note_id=other)
        await Links(copy.database).create(OWNER, link)

        await copy.work()

        assert models.compared == []
        assert await listed(copy) == ()

    tell(story)


def test_linking_the_two_yourself_drops_one_not_yet_kept(tell: Tell) -> None:
    async def story(copy: Again, models: Noticing) -> None:
        one, other = await two_notes(copy)
        assert len(await listed(copy)) == 1

        link = NewLink(link_id=uuid4(), from_note_id=other, to_note_id=one)
        await Links(copy.database).create(OWNER, link)

        assert await listed(copy) == ()

    tell(story)


def test_an_answer_of_no_is_not_asked_again(tell: Tell) -> None:
    async def story(copy: Again, models: Noticing) -> None:
        models.connects = False
        one, other = await two_notes(copy)

        await save_again(copy, one, other)

        assert len(models.compared) == 1
        assert await listed(copy) == ()

    tell(story)


def test_self_2_a_journal_page_is_compared_on_this_computer_only(tell: Tell) -> None:
    async def story(copy: Again, models: Noticing) -> None:
        await copy.write(AGAIN)
        await copy.work()
        vault = KeyVault(copy.settings.secret_file)
        cloud = CloudSettings(copy.database, vault)
        key = SecretStr(KEYS[Company.ANTHROPIC])
        await cloud.save_key(OWNER, Company.ANTHROPIC, key)
        await cloud.set_runs_on(OWNER, RunsOn.CLOUD)
        page = await DailyPages(copy.database).page(OWNER, date(2026, 1, 1))
        version = page.note.version
        await Notes(copy.database).save(OWNER, change(version, (uuid4(), WORRY)))
        await copy.queue.note_saved(OWNER, version.note_id)

        await copy.work()

        assert not any(WORRY in body for body in models.to_cloud)
        [found] = await listed(copy)
        assert found.level == "local_only"

    tell(story)


def test_self_3_a_note_in_a_separate_world_is_never_used(tell: Tell) -> None:
    async def story(copy: Again, models: Noticing) -> None:
        spaces = Spaces(copy.database, linked_outside)
        space = NewSpace(id=uuid4(), name="Novel", template=TemplateName.STORY)
        await spaces.create(OWNER, space)
        character, other = await copy.write(WORRY), await copy.write(AGAIN)
        await spaces.add_note(OWNER, space.id, character)

        await copy.work()
        await save_again(copy, character, other)

        assert models.compared == []
        assert await listed(copy) == ()

    tell(story)


def test_self_4_a_rejected_connection_does_not_come_back(tell: Tell) -> None:
    async def story(copy: Again, models: Noticing) -> None:
        one, other = await two_notes(copy)
        [found] = await listed(copy)
        connections = Connections(copy.database)

        await connections.choose(OWNER, found.connection_id, Answer.REJECTED)
        await save_again(copy, one, other)

        assert await listed(copy) == ()
        assert len(models.compared) == 1
        # And it can be taken back.
        await connections.choose(OWNER, found.connection_id, Answer.SUGGESTED)
        assert [x.connection_id for x in await listed(copy)] == [found.connection_id]

    tell(story)


def test_keep_and_reject_survive_a_rebuild(tell: Tell) -> None:
    async def story(copy: Again, models: Noticing) -> None:
        notes = [await copy.write(words) for words in (WORRY, AGAIN, "Leeds again.")]
        await copy.work()
        await save_again(copy, *notes)
        connections = Connections(copy.database)
        first, second, *_ = await listed(copy)
        await connections.choose(OWNER, first.connection_id, Answer.KEPT)
        await connections.choose(OWNER, second.connection_id, Answer.REJECTED)
        before = await listed(copy)

        await copy.rebuilds.start(OWNER, Choice.LOCAL)
        await copy.read_all()
        await copy.rebuilds.accept(OWNER)
        asked = len(models.compared)
        await save_again(copy, *notes)

        after = await listed(copy)
        assert after == before
        kept = {x.connection_id for x in after if x.state == ConnectionState.KEPT}
        assert kept == {first.connection_id}
        assert second.connection_id not in {x.connection_id for x in after}
        assert len(models.compared) == asked

    tell(story)


def test_a_deleted_note_takes_its_connections(tell: Tell) -> None:
    async def story(copy: Again, models: Noticing) -> None:
        one, _ = await two_notes(copy)

        await NoteDeletion(copy.database).delete(OWNER, one)

        async with copy.database.transaction() as session:
            assert (await read_graph_archive(session, OWNER)).connections == ()

    tell(story)


def test_marking_a_note_no_ai_removes_what_used_it(tell: Tell) -> None:
    async def story(copy: Again, models: Noticing) -> None:
        one, _ = await two_notes(copy)

        await NotePrivacy(copy.database).choose(OWNER, one, PrivacySetting.NO_AI)
        await copy.queue.privacy_changed(OWNER, one)

        async with copy.database.transaction() as session:
            assert (await read_graph_archive(session, OWNER)).connections == ()

    tell(story)


def test_with_the_local_model_off_the_job_waits(tell: Tell) -> None:
    async def story(copy: Again, models: Noticing) -> None:
        models.off_for_connections = True

        await two_notes(copy)

        assert await listed(copy) == ()
        jobs = await ConnectionStates(copy.database).of(OWNER)
        assert (jobs.waiting, jobs.failed) == (True, False)

    tell(story)


def test_another_account_sees_and_chooses_nothing(tell: Tell) -> None:
    async def story(copy: Again, models: Noticing) -> None:
        await two_notes(copy)
        [found] = await listed(copy)
        connections = Connections(copy.database)

        assert await connections.listed(OTHER) == ()
        with pytest.raises(ConnectionNotFoundError):
            await connections.choose(OTHER, found.connection_id, Answer.KEPT)

    tell(story)
