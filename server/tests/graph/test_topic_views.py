"""CL-2: the views on one topic, by date."""

from datetime import UTC, date, datetime
from uuid import UUID, uuid4

import pytest

from sonder.graph.service import Merging, linked_outside
from sonder.graph.stated_view_service import NewView, StatedViews, Topic
from sonder.graph.topic_view_service import DatedView, TopicViews
from sonder.library.service import NoteDeletion
from sonder.notes.service import DailyPages, NotePrivacy, PrivacySetting
from sonder.spaces.service import NewSpace, Spaces, TemplateName
from tests.accounts_in_database import OTHER, OWNER
from tests.graph.test_findings import Run, Stored, World, run, settings
from tests.graph.test_merging import found_in, item_of
from tests.notes.builders import change

__all__ = ["run", "settings"]

pytestmark = pytest.mark.integration

LOVE = "I think Leeds is wonderful."
HATE = "I think Leeds is dreadful."


async def said(
    world: World,
    note: Stored,
    quote: str,
    name: str = "Leeds",
    topic_note: UUID | None = None,
) -> None:
    topic = Topic(name=name, note_id=topic_note)
    view = NewView(topic=topic, passage_id=note.paragraph_id, quote=quote)
    async with world.database.transaction() as session:
        await StatedViews(world.database).store_in(session, OWNER, note.note_id, [view])


async def journal(world: World, day: date, words: str) -> Stored:
    page = await DailyPages(world.database).page(OWNER, day)
    paragraph = uuid4()
    saved = await world.notes.save(OWNER, change(page.note.version, (paragraph, words)))
    return Stored(page.note.version.note_id, saved.version.id, paragraph)


async def listed(world: World, topic: Stored) -> tuple[DatedView, ...]:
    return await TopicViews(world.database).of_note(OWNER, topic.note_id)


def test_clam_1_opposite_views_are_both_listed_with_their_days(run: Run) -> None:
    async def scenario(world: World) -> None:
        leeds = await world.note("Leeds")
        later = await journal(world, date(2026, 3, 12), HATE)
        await said(world, later, HATE)
        earlier = await journal(world, date(2025, 3, 10), LOVE)
        await said(world, earlier, LOVE)

        views = await listed(world, leeds)

        assert [(v.day, v.quote, v.journal) for v in views] == [
            (date(2025, 3, 10), LOVE, True),
            (date(2026, 3, 12), HATE, True),
        ]

    run(scenario)


def test_a_plain_notes_view_is_dated_when_the_words_were_saved(run: Run) -> None:
    async def scenario(world: World) -> None:
        leeds = await world.note("Leeds")
        note = await world.note(LOVE)
        await said(world, note, LOVE, topic_note=leeds.note_id)

        [view] = await listed(world, leeds)

        assert (view.day, view.journal) == (datetime.now(UTC).date(), False)
        assert view.note_name == LOVE

    run(scenario)


def test_clam_6_deleting_a_note_removes_its_views(run: Run) -> None:
    async def scenario(world: World) -> None:
        leeds = await world.note("Leeds")
        note = await world.note(LOVE)
        await said(world, note, LOVE)

        await NoteDeletion(world.database).delete(OWNER, note.note_id)

        assert await listed(world, leeds) == ()

    run(scenario)


def test_words_changed_or_marked_no_ai_are_not_shown(run: Run) -> None:
    async def scenario(world: World) -> None:
        leeds = await world.note("Leeds")
        edited = await world.note(LOVE)
        kept_from_ai = await world.note(HATE)
        await said(world, edited, LOVE)
        await said(world, kept_from_ai, HATE)
        version = (await world.notes.latest(OWNER, edited.note_id)).version

        await world.notes.save(
            OWNER, change(version, (edited.paragraph_id, "Leeds is a city."))
        )
        await NotePrivacy(world.database).choose(
            OWNER, kept_from_ai.note_id, PrivacySetting.NO_AI
        )

        assert await listed(world, leeds) == ()

    run(scenario)


def test_a_story_lends_no_views_and_shows_none(run: Run) -> None:
    async def scenario(world: World) -> None:
        leeds = await world.note("Leeds")
        scene = await world.note(LOVE)
        invented = await world.note("Leeds")
        mine = await world.note(HATE)
        await said(world, scene, LOVE)
        await said(world, mine, HATE)
        spaces = Spaces(world.database, linked_outside)
        story = NewSpace(id=uuid4(), name=str(uuid4()), template=TemplateName.STORY)
        await spaces.create(OWNER, story)
        await spaces.add_note(OWNER, story.id, scene.note_id)
        await spaces.add_note(OWNER, story.id, invented.note_id)

        assert [v.quote for v in await listed(world, leeds)] == [HATE]
        assert await listed(world, invented) == ()

    run(scenario)


def test_a_merged_name_is_the_same_topic(run: Run) -> None:
    async def scenario(world: World) -> None:
        topic = await world.note("Priya")
        first = await found_in(world, "Priya called.", "Priya")
        second = await found_in(world, "Pri is often late.", "Pri")
        await said(world, second, "Pri is often late.", name="Pri")
        assert await listed(world, topic) == ()

        await Merging(world.database).merge(
            OWNER, await item_of(world, first), await item_of(world, second)
        )

        assert [v.note_id for v in await listed(world, topic)] == [second.note_id]

    run(scenario)


def test_a_view_tied_to_another_note_of_the_same_name_stays_there(run: Run) -> None:
    async def scenario(world: World) -> None:
        one = await world.note("Sam")
        other = await world.note("Sam")
        note = await world.note("I think Sam is kind.")
        await said(world, note, "I think Sam is kind.", "Sam", topic_note=one.note_id)

        assert len(await listed(world, one)) == 1
        assert await listed(world, other) == ()

    run(scenario)


def test_not_my_view_hides_it_until_taken_back(run: Run) -> None:
    async def scenario(world: World) -> None:
        leeds = await world.note("Leeds")
        note = await world.note(LOVE)
        await said(world, note, LOVE)
        [view] = await listed(world, leeds)

        await StatedViews(world.database).reject(OWNER, view.view_id)
        assert await listed(world, leeds) == ()

        await StatedViews(world.database).take_back(OWNER, view.view_id)
        assert await listed(world, leeds) == (view,)

    run(scenario)


def test_another_account_sees_no_views(run: Run) -> None:
    async def scenario(world: World) -> None:
        leeds = await world.note("Leeds")
        note = await world.note(LOVE)
        await said(world, note, LOVE)
        theirs = await world.note("Leeds", owner=OTHER)
        views = TopicViews(world.database)

        assert await views.of_note(OTHER, leeds.note_id) == ()
        assert await views.of_note(OTHER, theirs.note_id) == ()

    run(scenario)
