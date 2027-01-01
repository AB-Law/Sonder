"""Reading everything again into a second set, then keeping one (REVW-3, REVW-4)."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

import pytest
from pydantic import SecretStr
from sqlalchemy import text

from sonder.ai_gateway.service import (
    AccountModels,
    CloudSettings,
    Company,
    KeyVault,
    RunsOn,
)
from sonder.extraction.rebuild_service import (
    Choice,
    NotReadyError,
    RebuildEstimates,
    Rebuilds,
    RebuildState,
    RebuildSteps,
    StepKey,
    StepTiming,
)
from sonder.graph.service import (
    Answers,
    Findings,
    Links,
    Merging,
    Questions,
    read_decisions,
    read_graph_archive,
)
from sonder.notes.service import NotePrivacy, PrivacySetting
from tests.accounts_in_database import OTHER, OWNER
from tests.ai_gateway.pretend_companies import KEYS
from tests.extraction.builders import Setup
from tests.extraction.conftest import Work
from tests.extraction.test_linking import Copy, PretendModels

pytestmark = pytest.mark.integration

Run = Callable[[Work], None]


class SecondModel(PretendModels):
    """Unsure about a passage that says "maybe". `extra` names a second reading."""

    def _answer(self, task: str, passages: list[str]) -> object:
        if task == "match_name":
            verdict = "unsure" if "maybe" in passages[0] else "same"
            others = len(passages) - 1
            return {"verdicts": [verdict] * others, "reasons": ["Why."] * others}
        return super()._answer(task, passages)


class Again(Copy):
    """A copy that has read its notes once, and can read them all again."""

    def __init__(self, setup: Setup, models: PretendModels, folder: Path) -> None:
        super().__init__(setup, models, folder)
        self.accounts = AccountModels(self.database, self.settings, models.transport)
        self.rebuilds = Rebuilds(self.database, self.accounts)
        self.steps = RebuildSteps(self.database, self.accounts, StepTiming())

    async def key(self) -> StepKey:
        query = text("SELECT set_id, ticket FROM rebuild WHERE owner_id = :owner")
        async with self.database.transaction() as session:
            row = (await session.execute(query, {"owner": OWNER})).one()
        return StepKey(owner=OWNER, set_id=row[0], ticket=row[1])

    async def step(self) -> RebuildState:
        await self.steps.run(await self.key())
        return (await self.rebuilds.status(OWNER)).state

    async def read_all(self) -> None:
        for _ in range(30):
            if await self.step() is RebuildState.READY:
                return
        raise AssertionError("The rebuild did not finish.")

    async def graph(self) -> tuple[object, ...]:
        """What the app shows, without IDs."""
        async with self.database.transaction() as session:
            graph = await read_graph_archive(session, OWNER)
            rejected = await read_decisions(session, OWNER)
        items = {x.id: x for x in graph.entities}
        return (
            sorted(
                (items[m.entity_id].name, str(m.note_id), m.quote)
                for m in graph.mentions
            ),
            sorted(
                (str(x.from_note_id), str(x.to_note_id), x.origin) for x in graph.links
            ),
            sorted(x.name for x in graph.entities if x.merged_into),
            sorted((x.name, x.state) for x in graph.suggestions),
            len(rejected),
        )

    async def keep_local(self, note_id: UUID) -> None:
        privacy = NotePrivacy(self.database)
        await privacy.choose(OWNER, note_id, PrivacySetting.LOCAL_ONLY)

    async def item_names(self, note_id: UUID) -> list[str]:
        return sorted(m.name for m in (await self.found(note_id)).mentions)


Story = Callable[[Again], Awaitable[None]]
Tell = Callable[[PretendModels, Story], None]


@pytest.fixture
def tell(run: Run, tmp_path: Path) -> Tell:
    def with_copy(models: PretendModels, story: Story) -> None:
        async def work(setup: Setup) -> None:
            async with setup.database.transaction() as session:
                for table in ("ai_set", "entity", "decision", "ai_key"):
                    await session.execute(text(f"TRUNCATE {table} CASCADE"))
            await story(Again(setup, models, tmp_path))

        run(work)

    return with_copy


@dataclass
class Decided:
    """The notes of a library you have made choices about."""

    notes: dict[str, UUID]
    doubt_question: UUID


async def decide_before(copy: Again) -> Decided:
    """A merge by hand, an approved question and a rejected one."""
    words = {
        "priya": "Priya",
        "noor": "Noor",
        "kiran": "Kiran",
        "lunch": "Lunch with Priya and Noor",
        "hills": "Meera spoke of the hills",
        "river": "Mira spoke of the river",
        "doubt": "It was maybe Noor at the door",
        "unsure": "It was maybe Kiran at the gate",
    }
    notes = {key: await copy.write(text_) for key, text_ in words.items()}
    await copy.work()
    meera = (await copy.found(notes["hills"])).mentions[0].entity_id
    mira = (await copy.found(notes["river"])).mentions[0].entity_id
    await Merging(copy.database).merge(OWNER, meera, mira)
    asked = {
        x.note_id: x.suggestion_id
        for x in await Questions(copy.database).open(OWNER)
        if x.target_note_id
    }
    await Answers(copy.database).approve(OWNER, asked[notes["doubt"]])
    await Answers(copy.database).reject(OWNER, asked[notes["unsure"]])
    return Decided(notes, asked[notes["doubt"]])


async def reject_while_rebuilding(copy: Again, notes: dict[str, UUID]) -> None:
    """A rejected link and a rejected item, after the new set read them."""
    await copy.rebuilds.start(OWNER, Choice.LOCAL)
    await copy.read_all()
    links = await Links(copy.database).outgoing(OWNER, notes["lunch"])
    to_priya = next(x for x in links if x.link.to_note_id == notes["priya"])
    await Links(copy.database).remove(OWNER, to_priya.link.id)
    there = (await copy.found(notes["unsure"])).mentions[0]
    await Findings(copy.database).reject_mention(OWNER, there.mention_id)


async def linked_from(copy: Again, note_id: UUID) -> set[UUID]:
    links = await Links(copy.database).outgoing(OWNER, note_id)
    return {x.link.to_note_id for x in links}


async def assert_decisions_stand(copy: Again, decided: Decided) -> None:
    notes = decided.notes
    assert await copy.item_names(notes["river"]) == ["Meera"]
    assert await linked_from(copy, notes["lunch"]) == {notes["noor"]}
    assert await linked_from(copy, notes["doubt"]) == {notes["noor"]}
    assert await linked_from(copy, notes["unsure"]) == set()
    # An answer can still be taken back.
    await Answers(copy.database).take_back(OWNER, decided.doubt_question)
    assert await linked_from(copy, notes["doubt"]) == set()


def test_revw_3_every_approval_rejection_and_merge_still_stands(tell: Tell) -> None:
    models = SecondModel("Priya", "Meera", "Mira", "Noor", "Kiran")

    async def story(copy: Again) -> None:
        decided = await decide_before(copy)
        await reject_while_rebuilding(copy, decided.notes)
        before = await copy.graph()
        asked = await Questions(copy.database).open(OWNER)

        comparison = await copy.rebuilds.compare(OWNER)
        assert await copy.graph() == before
        await copy.rebuilds.accept(OWNER)

        assert await copy.graph() == before
        assert (comparison.added, comparison.gone) == ((), ())
        assert comparison.answers_kept == 5
        # What you had not answered is still asked, and nothing you had.
        after = await Questions(copy.database).open(OWNER)
        assert [(x.note_id, x.name) for x in after] == [
            (x.note_id, x.name) for x in asked
        ]
        await assert_decisions_stand(copy, decided)

    tell(models, story)


def test_a_new_model_shows_what_is_added_and_gone_and_merges_stay(
    tell: Tell,
) -> None:
    models = SecondModel("Meera", "Mira", "Arun")

    async def story(copy: Again) -> None:
        hills = await copy.write("Meera spoke of the hills")
        river = await copy.write("Mira spoke of the river with Ada")
        walk = await copy.write("A walk with Arun")
        await copy.work()
        meera = (await copy.found(hills)).mentions[0].entity_id
        mira = (await copy.found(river)).mentions[0].entity_id
        await Merging(copy.database).merge(OWNER, meera, mira)

        # The new model finds Ada, and misses Arun and Mira.
        models.people = ("Meera", "Ada")
        await copy.rebuilds.start(OWNER, Choice.LOCAL)
        await copy.read_all()
        comparison = await copy.rebuilds.compare(OWNER)
        await copy.rebuilds.accept(OWNER)

        assert [x.name for x in comparison.added] == ["Ada"]
        assert [x.name for x in comparison.gone] == ["Arun"]
        assert await copy.item_names(river) == ["Ada", "Meera"]
        assert await copy.item_names(walk) == []
        assert (await copy.rebuilds.status(OWNER)).state is RebuildState.NONE

    tell(models, story)


def test_revw_4_a_rebuild_cancelled_halfway_changes_nothing(tell: Tell) -> None:
    models = SecondModel("Priya")

    async def story(copy: Again) -> None:
        await copy.write("Priya")
        await copy.write("Lunch with Priya")
        await copy.work()
        before = await copy.graph()

        models.people = ()
        await copy.rebuilds.start(OWNER, Choice.LOCAL)
        key = await copy.key()
        await copy.step()
        with pytest.raises(NotReadyError):
            await copy.rebuilds.accept(OWNER)
        await copy.rebuilds.discard(OWNER)
        # A step already queued does nothing.
        await copy.steps.run(key)

        assert await copy.graph() == before
        assert (await copy.rebuilds.status(OWNER)).state is RebuildState.NONE

    tell(models, story)


def test_after_a_crash_it_goes_on_where_it_was(tell: Tell) -> None:
    models = SecondModel("Priya")

    async def story(copy: Again) -> None:
        for words in ("Priya", "Lunch with Priya", "Tea with Priya"):
            await copy.write(words)
        await copy.work()
        before = await copy.graph()
        await copy.rebuilds.start(OWNER, Choice.LOCAL)
        await copy.step()
        lost = await copy.key()

        await copy.rebuilds.resume()
        asked = len(models.asked)
        await copy.steps.run(lost)
        assert len(models.asked) == asked
        assert (await copy.rebuilds.status(OWNER)).done == 1

        await copy.read_all()
        await copy.rebuilds.accept(OWNER)
        assert await copy.graph() == before

    tell(models, story)


def test_a_model_that_is_off_stops_it_until_it_goes_on(tell: Tell) -> None:
    models = SecondModel("Priya")

    async def story(copy: Again) -> None:
        await copy.write("Lunch with Priya")
        await copy.work()
        await copy.rebuilds.start(OWNER, Choice.LOCAL)
        models.off = True
        assert await copy.step() is RebuildState.STOPPED

        models.off = False
        await copy.rebuilds.go_on(OWNER)
        await copy.read_all()

    tell(models, story)


def test_a_note_edited_after_it_is_ready_is_read_again(tell: Tell) -> None:
    models = SecondModel("Priya", "Noor")

    async def story(copy: Again) -> None:
        note = await copy.write("Lunch with Priya")
        await copy.work()
        await copy.rebuilds.start(OWNER, Choice.LOCAL)
        await copy.read_all()

        await copy.rewrite(note, "Lunch with Noor")
        await copy.queue.note_saved(OWNER, note)
        await copy.work()
        await copy.rebuilds.accept(OWNER)
        await copy.work()

        assert await copy.item_names(note) == ["Noor"]

    tell(models, story)


def test_the_cost_is_shown_and_the_limit_pauses_it(tell: Tell) -> None:
    models = SecondModel("Priya")

    async def story(copy: Again) -> None:
        await copy.write("Lunch with Priya")
        await copy.keep_local(await copy.write("A private walk"))
        cloud = CloudSettings(
            copy.database, KeyVault(copy.settings.secret_file), models.transport
        )
        await cloud.save_key(
            OWNER, Company.ANTHROPIC, SecretStr(KEYS[Company.ANTHROPIC])
        )
        await cloud.set_runs_on(OWNER, RunsOn.CLOUD)
        await cloud.set_cap(OWNER, 0)

        options = await RebuildEstimates(copy.database, copy.accounts).options(OWNER)
        assert options.cloud is not None
        assert (options.cloud.cloud_notes, options.cloud.private_notes) == (1, 1)
        assert options.cloud.cost_microdollars > 0
        assert options.cloud.left_microdollars == 0

        await copy.rebuilds.start(OWNER, Choice.CLOUD)
        assert await copy.step() is RebuildState.PAUSED_LIMIT
        # Neither sent, nor read by the local model instead.
        assert not models.to_cloud
        assert not models.asked

    tell(models, story)


def test_another_account_sees_no_rebuild(tell: Tell) -> None:
    async def story(copy: Again) -> None:
        await copy.write("Lunch with Priya")
        await copy.rebuilds.start(OWNER, Choice.LOCAL)

        assert (await copy.rebuilds.status(OTHER)).state is RebuildState.NONE
        await copy.rebuilds.discard(OTHER)
        with pytest.raises(NotReadyError):
            await copy.rebuilds.accept(OTHER)
        assert (await copy.rebuilds.status(OWNER)).state is RebuildState.READING

    tell(SecondModel("Priya"), story)
