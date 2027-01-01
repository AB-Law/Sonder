"""CL-1: your views on the topics AI found, against pretend models."""

from collections.abc import Awaitable, Callable
from datetime import date
from pathlib import Path
from uuid import UUID, uuid4

import httpx2
import pytest
from pydantic import SecretStr
from sqlalchemy import text

from sonder.ai_gateway.service import CloudSettings, Company, KeyVault, RunsOn
from sonder.ai_gateway.task_spending_service import TaskSpending
from sonder.extraction.rebuild_service import Choice
from sonder.extraction.view_switch_service import ViewSwitch
from sonder.graph.service import linked_outside, read_graph_archive
from sonder.graph.stated_view_service import (
    StatedView,
    StatedViews,
    ViewNotFoundError,
)
from sonder.library.service import NoteDeletion
from sonder.notes.service import DailyPages, NotePrivacy, PrivacySetting
from sonder.spaces.service import NewSpace, Spaces, TemplateName
from tests.accounts_in_database import OTHER, OWNER
from tests.ai_gateway.pretend_companies import KEYS
from tests.extraction.builders import Setup
from tests.extraction.conftest import Work
from tests.extraction.test_linking import PretendModels
from tests.extraction.test_rebuild import Again

pytestmark = pytest.mark.integration

Run = Callable[[Work], None]

SAID = "I think Leeds is the best place to live."


class Viewing(PretendModels):
    """Leeds is found wherever it is named, and "I think" starts a view."""

    def __init__(self) -> None:
        super().__init__("Leeds")
        self.viewed: list[list[str]] = []
        self.off_for_reading = False

    def _answer(self, task: str, passages: list[str]) -> object:
        if task == "read_note" and self.off_for_reading:
            raise httpx2.ConnectError("off")
        if task == "find_views":
            self.viewed.append(passages)
            views = [
                {"topic": "Leeds", "quote": words}
                for words in passages
                if "I think" in words
            ]
            return {"views": views}
        if task == "find_connections":
            return {
                "connected": False,
                "reason": "",
                "first_quote": "",
                "second_quote": "",
            }
        return super()._answer(task, passages)


Story = Callable[[Again, Viewing], Awaitable[None]]
Tell = Callable[[Story], None]


@pytest.fixture
def tell(run: Run, tmp_path: Path) -> Tell:
    def with_copy(story: Story) -> None:
        async def work(setup: Setup) -> None:
            async with setup.database.transaction() as session:
                for table in ("ai_set", "entity", "decision", "ai_key", "space"):
                    await session.execute(text(f"TRUNCATE {table} CASCADE"))
                await session.execute(text("TRUNCATE view_switch"))
            models = Viewing()
            await story(Again(setup, models, tmp_path), models)

        run(work)

    return with_copy


async def views(copy: Again, note_id: UUID) -> tuple[StatedView, ...]:
    return await StatedViews(copy.database).of_note(OWNER, note_id)


async def add_key(copy: Again) -> None:
    cloud = CloudSettings(copy.database, KeyVault(copy.settings.secret_file))
    key = SecretStr(KEYS[Company.ANTHROPIC])
    await cloud.save_key(OWNER, Company.ANTHROPIC, key)
    await cloud.set_runs_on(OWNER, RunsOn.CLOUD)


async def save_and_work(copy: Again, note_id: UUID, words: str) -> None:
    await copy.rewrite(note_id, words)
    await copy.queue.note_saved(OWNER, note_id)
    await copy.work()


def test_a_view_is_kept_with_its_exact_quote_and_topic(tell: Tell) -> None:
    async def story(copy: Again, models: Viewing) -> None:
        note = await copy.write(SAID)

        await copy.work()

        [view] = await views(copy, note)
        assert (view.topic_name, view.quote) == ("Leeds", SAID)

    tell(story)


def test_clam_2_a_journal_view_is_read_by_the_local_model_only(tell: Tell) -> None:
    async def story(copy: Again, models: Viewing) -> None:
        await add_key(copy)
        page = await _journal_page(copy)

        await copy.work()

        assert [SAID] in models.viewed
        assert SAID not in "".join(models.to_cloud)
        assert len(await views(copy, page)) == 1

    tell(story)


def test_clam_3_a_story_characters_view_is_not_stored(tell: Tell) -> None:
    async def story(copy: Again, models: Viewing) -> None:
        note = await copy.write(SAID)
        novel = NewSpace(id=uuid4(), name=str(uuid4()), template=TemplateName.STORY)
        spaces = Spaces(copy.database, linked_outside)
        await spaces.create(OWNER, novel)
        await spaces.add_note(OWNER, novel.id, note)

        await copy.work()

        assert models.viewed == []
        assert await views(copy, note) == ()

    tell(story)


def test_clam_4_a_rejected_view_does_not_come_back(tell: Tell) -> None:
    async def story(copy: Again, models: Viewing) -> None:
        note = await copy.write(SAID)
        await copy.work()
        [view] = await views(copy, note)
        await StatedViews(copy.database).reject(OWNER, view.view_id)

        await save_and_work(copy, note, f"Still, {SAID}")
        assert await views(copy, note) == ()

        await copy.rebuilds.start(OWNER, Choice.LOCAL)
        await copy.read_all()
        await copy.rebuilds.accept(OWNER)
        await save_and_work(copy, note, SAID)
        assert await views(copy, note) == ()

        await StatedViews(copy.database).take_back(OWNER, view.view_id)
        assert [v.view_id for v in await views(copy, note)] == [view.view_id]

    tell(story)


def test_clam_9_a_note_with_no_found_topic_causes_no_call(tell: Tell) -> None:
    async def story(copy: Again, models: Viewing) -> None:
        await copy.write("I think rain is underrated.")

        await copy.work()

        assert models.viewed == []
        assert "find_views" not in models.asked

    tell(story)


def test_clam_10_with_the_switch_off_no_call_is_made(tell: Tell) -> None:
    async def story(copy: Again, models: Viewing) -> None:
        note = await copy.write(SAID)
        await copy.work()
        await ViewSwitch(copy.database).turn(OWNER, on=False)
        models.viewed.clear()

        await save_and_work(copy, note, f"Still, {SAID}")

        assert models.viewed == []
        # What was found stays.
        assert [v.quote for v in await views(copy, note)] == [SAID]
        assert await ViewSwitch(copy.database).is_on(OTHER)

    tell(story)


def test_clam_10_its_cost_is_apart_from_other_ai_cost(tell: Tell) -> None:
    async def story(copy: Again, models: Viewing) -> None:
        query = text(
            "INSERT INTO ai_call (id, owner_id, task, model, place, result, "
            "input_tokens, output_tokens, cost_microdollars) VALUES "
            "(gen_random_uuid(), :owner, :task, 'm', 'cloud', 'answered', 1, 1, :cost)"
        )
        async with copy.database.transaction() as session:
            for owner, task, cost in (
                (OWNER, "find_views", 120),
                (OWNER, "read_note", 900),
                (OTHER, "find_views", 7),
            ):
                values = {"owner": owner, "task": task, "cost": cost}
                await session.execute(query, values)

        spending = TaskSpending(copy.database)

        assert await spending.this_month(OWNER, "find_views") == 120

    tell(story)


def test_it_waits_until_the_note_is_read(tell: Tell) -> None:
    async def story(copy: Again, models: Viewing) -> None:
        models.off_for_reading = True
        note = await copy.write(SAID)

        await copy.work()

        query = text(
            "SELECT status FROM ai_job WHERE note_id = :note AND task = 'find_views'"
        )
        async with copy.database.transaction() as session:
            assert await session.scalar(query, {"note": note}) == "waiting"

    tell(story)


def test_no_ai_and_deleting_remove_the_words(tell: Tell) -> None:
    async def story(copy: Again, models: Viewing) -> None:
        marked, deleted = await copy.write(SAID), await copy.write(SAID)
        await copy.work()

        await _no_ai(copy, marked)
        await NoteDeletion(copy.database).delete(OWNER, deleted)

        assert await views(copy, marked) == ()
        async with copy.database.transaction() as session:
            assert (await read_graph_archive(session, OWNER)).views == ()

    tell(story)


def test_another_account_sees_and_changes_none_of_it(tell: Tell) -> None:
    async def story(copy: Again, models: Viewing) -> None:
        note = await copy.write(SAID)
        await copy.work()
        [view] = await views(copy, note)
        other = StatedViews(copy.database)

        assert await other.of_note(OTHER, note) == ()
        assert await other.topics_in(OTHER, note) == ()
        with pytest.raises(ViewNotFoundError):
            await other.reject(OTHER, view.view_id)
        with pytest.raises(ViewNotFoundError):
            await other.take_back(OTHER, view.view_id)
        async with copy.database.transaction() as session:
            assert (await read_graph_archive(session, OTHER)).views == ()
        assert len(await views(copy, note)) == 1

    tell(story)


async def _journal_page(copy: Again) -> UUID:
    page = await DailyPages(copy.database).page(OWNER, date(2026, 1, 3))
    note_id = page.note.version.note_id
    await copy.rewrite(note_id, SAID)
    await copy.queue.note_saved(OWNER, note_id)
    return note_id


async def _no_ai(copy: Again, note_id: UUID) -> None:
    await NotePrivacy(copy.database).choose(OWNER, note_id, PrivacySetting.NO_AI)
    await copy.queue.privacy_changed(OWNER, note_id)
