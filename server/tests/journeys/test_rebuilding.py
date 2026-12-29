"""Journeys that read everything again through the worker, then keep one set."""

import asyncio
from collections.abc import Callable
from contextvars import Context
from uuid import uuid4

import pytest

from sonder.extraction.rebuild_service import Choice, RebuildState
from sonder.graph.service import Findings, LinkKind, Links, NewLink
from tests.accounts_in_database import OTHER, OWNER
from tests.journeys.conftest import Journey
from tests.journeys.copy_of_sonder import Sonder
from tests.journeys.reading_again import read_again, rebuilds, state_of

pytestmark = pytest.mark.integration

Run = Callable[[Journey], None]

PRIYA = ("Priya", "Priya plays the violin.")
LUNCH = "Lunch with Priya, who brought her violin to Madurai."
SECRET = "Priya told me about her violin and her debts."


def test_r1_your_decisions_stand_in_the_new_results(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        priya = await sonder.write(*PRIYA)
        lunch = await sonder.write(LUNCH)
        idea = await sonder.write("An idea.")
        await sonder.work()
        links = Links(sonder.database)
        (by_ai,) = (await sonder.found(lunch.note_id)).links
        mine = await links.create(
            OWNER,
            NewLink(
                link_id=uuid4(),
                from_note_id=idea.note_id,
                to_note_id=priya.note_id,
                kind=LinkKind.CAUSES,
            ),
        )
        (place,) = [
            m
            for m in (await sonder.found(lunch.note_id)).mentions
            if m.name == "Madurai"
        ]

        async def remove_the_link() -> None:
            # As the app would: outside the new set the worker is filling.
            removal = links.remove(OWNER, by_ai.link.id)
            await asyncio.create_task(removal, context=Context())

        # One decision while the worker is reading, one once it is ready.
        sonder.ollama.model.meanwhile = remove_the_link
        assert await read_again(sonder) is RebuildState.READY
        await Findings(sonder.database).reject_mention(OWNER, place.mention_id)

        await rebuilds(sonder).compare(OWNER)
        await rebuilds(sonder).accept(OWNER)
        await sonder.work()

        assert await state_of(sonder) is RebuildState.NONE
        assert await sonder.targets(lunch.note_id) == []
        assert await sonder.items(lunch.note_id) == ["Priya"]
        (kept,) = await links.outgoing(OWNER, idea.note_id)
        assert kept.link == mine

    journey(steps)


def test_r2_a_new_model_changes_nothing_until_you_accept(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        lunch = await sonder.write(LUNCH)
        await sonder.work()
        sonder.ollama.model.forgets = {"Madurai"}

        assert await read_again(sonder) is RebuildState.READY
        comparison = await rebuilds(sonder).compare(OWNER)
        assert [x.name for x in comparison.gone] == ["Madurai"]
        assert await sonder.items(lunch.note_id) == ["Madurai", "Priya"]

        await rebuilds(sonder).discard(OWNER)
        await sonder.work()
        assert await sonder.items(lunch.note_id) == ["Madurai", "Priya"]

        assert await read_again(sonder) is RebuildState.READY
        await rebuilds(sonder).accept(OWNER)
        await sonder.work()
        assert await sonder.items(lunch.note_id) == ["Priya"]

    journey(steps)


def test_r3_reading_again_in_the_cloud_leaves_your_journal_home(
    journey: Run,
) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.add_key()
        await sonder.journal(SECRET)
        await sonder.write("An idea about Madurai.")
        await sonder.work()
        cloud, home = sonder.companies.model, sonder.ollama.model
        cloud.received.clear()
        home.received.clear()

        assert await read_again(sonder, Choice.CLOUD) is RebuildState.READY

        assert "Madurai" in cloud.all_text()
        assert SECRET not in cloud.all_text()
        assert SECRET in home.all_text()

    journey(steps)


def test_r4_a_model_that_stops_leaves_today_as_it_was(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        lunch = await sonder.write(LUNCH)
        await sonder.work()
        sonder.ollama.model.off = True

        assert await read_again(sonder) is RebuildState.STOPPED
        assert await sonder.items(lunch.note_id) == ["Madurai", "Priya"]

        sonder.ollama.model.off = False
        await rebuilds(sonder).go_on(OWNER)
        await sonder.work()
        assert await state_of(sonder) is RebuildState.READY

    journey(steps)


def test_r5_another_accounts_notes_are_not_read(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.write("Sam keeps a secret in Leeds.", owner=OTHER)
        await sonder.write(LUNCH)
        await sonder.work()
        sonder.ollama.model.received.clear()

        assert await read_again(sonder) is RebuildState.READY

        assert "Madurai" in sonder.ollama.model.all_text()
        assert "secret" not in sonder.ollama.model.all_text()
        assert (await rebuilds(sonder).status(OWNER)).total == 1
        assert (await rebuilds(sonder).status(OTHER)).state is RebuildState.NONE

    journey(steps)
