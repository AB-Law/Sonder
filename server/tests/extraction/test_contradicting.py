"""STOR-5 and what goes with it: contradictions, against pretend models."""

from collections.abc import Awaitable, Callable
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text

from sonder.extraction.contradiction_queue_service import ContradictionChecks
from sonder.graph.contradiction_service import (
    Contradiction,
    ContradictionNotFoundError,
    Contradictions,
)
from sonder.graph.service import linked_outside, read_graph_archive
from sonder.library.service import NoteDeletion
from sonder.notes.service import NotePrivacy, PrivacySetting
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
from tests.accounts_in_database import OTHER, OWNER
from tests.extraction.builders import Setup
from tests.extraction.conftest import Work
from tests.extraction.test_linking import PretendModels
from tests.extraction.test_rebuild import Again
from tests.extraction.test_viewing import add_key

pytestmark = pytest.mark.integration

Run = Callable[[Work], None]

DEAD = "By the first frost the minister was dead."
SPEAKS = "“Keep walking,” the minister said to them."


class Clashing(PretendModels):
    """The dead minister and the speaking one cannot both be true."""

    def __init__(self) -> None:
        super().__init__()
        self.compared: list[list[str]] = []

    def _answer(self, task: str, passages: list[str]) -> object:
        if task != "find_contradictions":
            if task in ("relate_notes", "find_connections"):
                return {
                    "connected": False,
                    "reason": "",
                    "first_quote": "",
                    "second_quote": "",
                }
            return super()._answer(task, passages)
        self.compared.append(passages)
        clash = {DEAD, SPEAKS} <= set(passages)
        return {
            "contradicts": clash,
            "reason": "He is dead, and he speaks." if clash else "",
            "first_quote": passages[0] if clash else "",
            "second_quote": passages[1] if clash else "",
        }


class Story:
    """Two scenes of one story, both drafts, read once."""

    def __init__(self, copy: Again, models: Clashing) -> None:
        self.copy = copy
        self.models = models
        self.spaces = Spaces(copy.database, linked_outside)
        self.space = uuid4()
        self.dead = self.speaks = uuid4()

    async def write(self) -> None:
        novel = NewSpace(id=self.space, name="Salt", template=TemplateName.STORY)
        await self.spaces.create(OWNER, novel)
        switches = Switches(status=True, timeline=False)
        await self.spaces.switch(OWNER, self.space, switches)
        self.dead = await self.copy.write(DEAD)
        self.speaks = await self.copy.write(SPEAKS)
        for note in (self.dead, self.speaks):
            await self.spaces.add_note(OWNER, self.space, note)
        await self.copy.work()

    async def mark(self, note: UUID, status: NoteStatus) -> None:
        change = StatusChange(status=status)
        await Statuses(self.copy.database).set(OWNER, self.space, note, change)
        if status is NoteStatus.CANON:
            await ContradictionChecks(self.copy.database).made_canon(OWNER, note)
        await self.copy.work()

    async def both_canon(self) -> None:
        await self.mark(self.dead, NoteStatus.CANON)
        await self.mark(self.speaks, NoteStatus.CANON)

    async def shown(self, note: UUID) -> tuple[Contradiction, ...]:
        beside = await CanonNotes(self.copy.database).beside(OWNER, note)
        return await Contradictions(self.copy.database).of_note(OWNER, note, beside)


Tell = Callable[[Callable[[Story], Awaitable[None]]], None]


@pytest.fixture
def tell(run: Run, tmp_path: Path) -> Tell:
    def with_story(told: Callable[[Story], Awaitable[None]]) -> None:
        async def work(setup: Setup) -> None:
            async with setup.database.transaction() as session:
                for table in ("ai_set", "entity", "decision", "ai_key", "space"):
                    await session.execute(text(f"TRUNCATE {table} CASCADE"))
            models = Clashing()
            story = Story(Again(setup, models, tmp_path), models)
            await story.write()
            await told(story)

        run(work)

    return with_story


def test_stor_5_nothing_until_both_are_canon(tell: Tell) -> None:
    async def told(story: Story) -> None:
        assert story.models.compared == []

        await story.mark(story.dead, NoteStatus.CANON)
        assert story.models.compared == []

        await story.mark(story.speaks, NoteStatus.CANON)

        [on_speaks] = await story.shown(story.speaks)
        [on_dead] = await story.shown(story.dead)
        assert (on_speaks.here.quote, on_speaks.there.quote) == (SPEAKS, DEAD)
        assert (on_dead.here.quote, on_dead.there.quote) == (DEAD, SPEAKS)

    tell(told)


def test_a_draft_hides_it_and_canon_again_brings_it_back(tell: Tell) -> None:
    async def told(story: Story) -> None:
        await story.both_canon()

        await story.mark(story.dead, NoteStatus.DRAFT)
        assert await story.shown(story.speaks) == ()

        await story.mark(story.dead, NoteStatus.CANON)
        assert len(await story.shown(story.speaks)) == 1

    tell(told)


def test_a_dismissed_one_stays_dismissed_until_taken_back(tell: Tell) -> None:
    async def told(story: Story) -> None:
        await story.both_canon()
        store = Contradictions(story.copy.database)
        [found] = await story.shown(story.speaks)
        await store.dismiss(OWNER, found.contradiction_id)

        await story.mark(story.speaks, NoteStatus.CANON)
        assert await story.shown(story.speaks) == ()

        await store.take_back(OWNER, found.contradiction_id)
        [again] = await story.shown(story.speaks)
        assert again.contradiction_id == found.contradiction_id

    tell(told)


def test_private_scenes_are_compared_on_this_computer_only(tell: Tell) -> None:
    async def told(story: Story) -> None:
        await add_key(story.copy)
        privacy = NotePrivacy(story.copy.database)
        await privacy.choose(OWNER, story.dead, PrivacySetting.LOCAL_ONLY)
        story.models.to_cloud.clear()

        await story.both_canon()

        assert len(await story.shown(story.speaks)) == 1
        assert DEAD not in "".join(story.models.to_cloud)

    tell(told)


def test_no_ai_and_deleting_remove_the_words(tell: Tell) -> None:
    async def told(story: Story) -> None:
        await story.both_canon()
        privacy = NotePrivacy(story.copy.database)
        await privacy.choose(OWNER, story.dead, PrivacySetting.NO_AI)
        await story.copy.queue.privacy_changed(OWNER, story.dead)

        async with story.copy.database.transaction() as session:
            assert (await read_graph_archive(session, OWNER)).contradictions == ()

        await privacy.choose(OWNER, story.dead, PrivacySetting.CLOUD_ALLOWED)
        await story.copy.queue.privacy_changed(OWNER, story.dead)
        await story.copy.work()
        await story.mark(story.speaks, NoteStatus.CANON)
        assert len(await story.shown(story.speaks)) == 1

        await NoteDeletion(story.copy.database).delete(OWNER, story.dead)
        async with story.copy.database.transaction() as session:
            assert (await read_graph_archive(session, OWNER)).contradictions == ()

    tell(told)


def test_another_account_sees_and_changes_none_of_it(tell: Tell) -> None:
    async def told(story: Story) -> None:
        await story.both_canon()
        store = Contradictions(story.copy.database)
        [found] = await story.shown(story.speaks)
        beside = await CanonNotes(story.copy.database).beside(OWNER, story.speaks)

        assert await store.of_note(OTHER, story.speaks, beside) == ()
        with pytest.raises(ContradictionNotFoundError):
            await store.dismiss(OTHER, found.contradiction_id)
        with pytest.raises(ContradictionNotFoundError):
            await store.take_back(OTHER, found.contradiction_id)

    tell(told)
