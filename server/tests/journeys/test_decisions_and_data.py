"""Journeys that check your decisions and your data through later changes."""

from collections.abc import Callable
from pathlib import Path
from uuid import uuid4

import pytest

from sonder.graph.service import (
    Findings,
    FoundNoteNotFoundError,
    LinkKind,
    Links,
    NewLink,
)
from sonder.library.service import ExportFormat, Exports, Imports, NoteDeletion
from tests.accounts_in_database import OTHER, OWNER, add_account
from tests.conftest import empty_database, migrate
from tests.journeys.conftest import Journey
from tests.journeys.copy_of_sonder import Sonder

pytestmark = pytest.mark.integration

Run = Callable[[Journey], None]

PRIYA = ("Priya", "Priya plays the violin.")
LUNCH = "Lunch with Priya, who brought her violin to Madurai."


def test_d1_what_you_removed_stays_removed_after_an_edit(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.write(*PRIYA)
        lunch = await sonder.write(LUNCH)
        await sonder.work()
        (link,) = (await sonder.found(lunch.note_id)).links
        await Links(sonder.database).remove(OWNER, link.link.id)
        (place,) = [
            m
            for m in (await sonder.found(lunch.note_id)).mentions
            if m.name == "Madurai"
        ]
        await Findings(sonder.database).reject_mention(OWNER, place.mention_id)

        await sonder.rewrite(lunch.note_id, LUNCH + " It rained.")
        await sonder.work()

        assert await sonder.targets(lunch.note_id) == []
        assert await sonder.items(lunch.note_id) == ["Priya"]

    journey(steps)


def test_d2_a_link_you_made_is_never_changed_by_ai(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        priya = await sonder.write(*PRIYA)
        lunch = await sonder.write(LUNCH)
        links = Links(sonder.database)
        mine = await links.create(
            OWNER,
            NewLink(
                link_id=uuid4(),
                from_note_id=lunch.note_id,
                to_note_id=priya.note_id,
                kind=LinkKind.CAUSES,
            ),
        )

        await sonder.work()

        (only,) = await links.outgoing(OWNER, lunch.note_id)
        assert only.link == mine

    journey(steps)


def test_d3_deleting_a_note_leaves_nothing_found_in_it(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        priya = await sonder.write(*PRIYA)
        lunch = await sonder.write(LUNCH)
        await sonder.work()

        await NoteDeletion(sonder.database).delete(OWNER, lunch.note_id)

        with pytest.raises(FoundNoteNotFoundError):
            await sonder.found(lunch.note_id)
        assert await Links(sonder.database).backlinks(OWNER, priya.note_id) == ()

    journey(steps)


def test_d4_findings_and_decisions_survive_export_and_import(
    journey: Run, tmp_path: Path
) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.write(*PRIYA)
        lunch = await sonder.write(LUNCH)
        await sonder.work()
        (link,) = (await sonder.found(lunch.note_id)).links
        await Links(sonder.database).remove(OWNER, link.link.id)
        before = await sonder.found(lunch.note_id)
        saved = tmp_path / "sonder.zip"
        exports = Exports(sonder.database, sonder.settings.files_dir)
        await exports.write(OWNER, ExportFormat.JSON, saved)

        with empty_database() as settings:
            migrate(settings)
            add_account(settings, OWNER)
            database = type(sonder.database)(settings.database_url)
            try:
                restored = Sonder(settings, database)
                await Imports(database, settings.files_dir).load(OWNER, saved)

                assert await restored.found(lunch.note_id) == before
                # The "no" came across too: reading again does not link them.
                await restored.rewrite(lunch.note_id, LUNCH + " It rained.")
                await restored.work()
                assert await restored.job(lunch.note_id) == "done"
                assert await restored.targets(lunch.note_id) == []
            finally:
                await database.close()

    journey(steps)


def test_d5_another_account_sees_none_of_it(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        theirs = await sonder.write(*PRIYA, owner=OTHER)
        lunch = await sonder.write(LUNCH)

        await sonder.work()

        # Their note about Priya is never offered for mine.
        assert await sonder.targets(lunch.note_id) == []
        with pytest.raises(FoundNoteNotFoundError):
            await Findings(sonder.database).of_note(OTHER, lunch.note_id)
        with pytest.raises(FoundNoteNotFoundError):
            await sonder.found(theirs.note_id)

    journey(steps)
