"""What the review queue shows, and a yes with a change."""

from uuid import UUID

import pytest

from sonder.graph.review_service import (
    About,
    EditedAnswers,
    Outcome,
    ReviewQueue,
)
from sonder.graph.service import (
    Answers,
    FoundAcrossWorldsError,
    Merging,
    SuggestionNotFoundError,
)
from sonder.notes.service import move_to_world
from tests.accounts_in_database import OTHER, OWNER
from tests.graph.test_findings import Run, World, run, settings
from tests.graph.test_merging import found_in, is_it, item_of

__all__ = ["run", "settings"]

pytestmark = pytest.mark.integration


async def two_adas(world: World) -> tuple[UUID, UUID]:
    """You have an Ada Okafor, and AI asks whether a new "Ada" is the same."""
    full = await found_in(world, "Ada Okafor spoke.", "Ada Okafor")
    keep = await item_of(world, full)
    short = await found_in(world, "Ada walked.", "Ada", is_it("Ada", item=keep))
    return keep, await item_of(world, short)


async def names(world: World) -> list[str]:
    return [x.name for x in await ReviewQueue(world.database).mergeable(OWNER)]


def test_a_card_shows_both_items_and_what_a_yes_would_hold(run: Run) -> None:
    async def scenario(world: World) -> None:
        await two_adas(world)

        (card,) = await ReviewQueue(world.database).waiting(OWNER)

        assert (card.about, card.mentions, card.private) == (About.ITEMS, 2, False)
        assert (card.first.name, card.first.notes, card.first.quote) == (
            "Ada Okafor",
            1,
            "Ada Okafor",
        )
        assert (card.second.name, card.second.note_name) == ("Ada", "Ada walked.")
        assert await ReviewQueue(world.database).waiting(OTHER) == ()

    run(scenario)


def test_approving_under_the_newer_name_can_be_taken_back(run: Run) -> None:
    async def scenario(world: World) -> None:
        await two_adas(world)
        queue = ReviewQueue(world.database)
        (card,) = await queue.waiting(OWNER)

        await EditedAnswers(world.database).approve_as_new_name(
            OWNER, card.suggestion_id
        )

        assert await names(world) == ["Ada"]
        (done,) = await queue.decided(OWNER)
        assert (done.outcome, done.name, done.other_name) == (
            Outcome.MERGED,
            "Ada",
            "Ada Okafor",
        )

        await Answers(world.database).take_back(OWNER, card.suggestion_id)

        assert await names(world) == ["Ada", "Ada Okafor"]
        assert await queue.waiting(OWNER) == (card,)
        assert await queue.decided(OWNER) == ()

    run(scenario)


def test_a_merge_by_hand_is_listed_until_split_apart(run: Run) -> None:
    async def scenario(world: World) -> None:
        keep, other = await two_adas(world)
        queue, merging = ReviewQueue(world.database), Merging(world.database)

        await merging.merge(OWNER, keep, other)

        (done,) = await queue.decided(OWNER)
        assert (done.id, done.outcome) == (other, Outcome.MERGED_BY_HAND)
        assert (done.name, done.other_name) == ("Ada", "Ada Okafor")
        assert await queue.waiting(OWNER) == ()
        assert await queue.decided(OTHER) == ()

        await merging.split_apart(OWNER, other)

        assert await queue.decided(OWNER) == ()

    run(scenario)


def test_picking_another_note_links_it_and_can_be_undone(run: Run) -> None:
    async def scenario(world: World) -> None:
        asked = await world.note("Ada the first")
        meant = await world.note("Ada the second")
        await found_in(world, "Ada walked.", "Ada", is_it("Ada", note=asked.note_id))
        queue, answers = ReviewQueue(world.database), EditedAnswers(world.database)
        (card,) = await queue.waiting(OWNER)
        assert (card.about, card.second.quote) == (About.NOTE, "Ada the first")
        note_id = card.first.note_id

        picked = await answers.approve_other_note(
            OWNER, card.suggestion_id, meant.note_id
        )

        (link,) = await world.links.outgoing(OWNER, note_id)
        assert link.link.to_note_id == meant.note_id
        done = {x.outcome for x in await queue.decided(OWNER)}
        assert done == {Outcome.LINKED, Outcome.NOT_NOTE}

        await answers.unpick(OWNER, card.suggestion_id, picked.picked_id)

        assert await world.links.outgoing(OWNER, note_id) == ()
        assert await queue.waiting(OWNER) == (card,)

    run(scenario)


def test_a_note_of_another_world_or_account_cannot_be_picked(run: Run) -> None:
    async def scenario(world: World) -> None:
        asked = await world.note("Ada")
        story = await world.note("Ada in the story")
        theirs = await world.note("Ada", owner=OTHER)
        await found_in(world, "Ada walked.", "Ada", is_it("Ada", note=asked.note_id))
        async with world.database.transaction() as session:
            await move_to_world(session, OWNER, [story.note_id], story.note_id)
        answers = EditedAnswers(world.database)
        (card,) = await ReviewQueue(world.database).waiting(OWNER)

        with pytest.raises(FoundAcrossWorldsError):
            await answers.approve_other_note(OWNER, card.suggestion_id, story.note_id)
        with pytest.raises(SuggestionNotFoundError):
            await answers.approve_other_note(OWNER, card.suggestion_id, theirs.note_id)
        with pytest.raises(SuggestionNotFoundError):
            await answers.approve_other_note(OTHER, card.suggestion_id, theirs.note_id)

    run(scenario)
