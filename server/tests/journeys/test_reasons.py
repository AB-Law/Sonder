"""Why AI asks: said on the question, and gone with the words it was made from."""

from collections.abc import Callable
from pathlib import Path

import pytest

from sonder.graph.review_service import ReviewQueue
from sonder.graph.service import read_graph_archive
from sonder.library.service import ExportFormat, Exports, Imports, NoteDeletion
from tests.accounts_in_database import OTHER, OWNER, add_account
from tests.conftest import empty_database, migrate
from tests.journeys.conftest import Journey
from tests.journeys.copy_of_sonder import Sonder

pytestmark = pytest.mark.integration

Run = Callable[[Journey], None]

WHY = "Only the name matches."


async def whys(sonder: Sonder) -> list[str | None]:
    return [x.reason for x in await ReviewQueue(sonder.database).waiting(OWNER)]


async def kept(sonder: Sonder) -> list[str | None]:
    """What is still in the database, shown or not."""
    async with sonder.database.transaction() as session:
        graph = await read_graph_archive(session, OWNER)
    return [x.reason.words if x.reason else None for x in graph.suggestions]


def test_a_question_says_why_to_its_owner_only(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.write("Sam", "A friend from work.")
        note = await sonder.write("Sam called today.")

        await sonder.work()

        assert set(await whys(sonder)) == {WHY}
        assert {x.reason for x in await sonder.suggestions(note.note_id)} == {WHY}
        assert await ReviewQueue(sonder.database).waiting(OTHER) == ()

    journey(steps)


def test_it_is_hidden_once_the_other_note_reads_differently(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        sam = await sonder.write("Sam", "A friend from work.")
        note = await sonder.write("Sam called today.")
        await sonder.work()

        await sonder.rewrite(sam.note_id, "Sam", "A neighbour.")

        asked = await sonder.suggestions(note.note_id)
        assert asked
        assert {x.reason for x in asked} == {None}

    journey(steps)


def test_it_is_deleted_with_a_note_it_was_made_from(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.write("Sam plays chess.")
        await sonder.work()
        other = await sonder.write("Sam", "A friend from work.")
        await sonder.work()
        note = await sonder.write("Sam called today.")
        await sonder.work()
        assert {x.reason for x in await sonder.suggestions(note.note_id)} == {WHY}

        await NoteDeletion(sonder.database).delete(OWNER, other.note_id)

        # The question about the item stays, without words made from that note.
        assert await sonder.suggestions(note.note_id)
        assert set(await kept(sonder)) == {None}

    journey(steps)


def test_it_comes_back_with_an_import(journey: Run, tmp_path: Path) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.write("Sam", "A friend from work.")
        await sonder.write("Sam called today.")
        await sonder.work()
        before = await whys(sonder)
        assert WHY in before
        saved = tmp_path / "sonder.zip"
        exports = Exports(sonder.database, sonder.settings.files_dir)
        await exports.write(OWNER, ExportFormat.JSON, saved)

        with empty_database() as settings:
            migrate(settings)
            add_account(settings, OWNER)
            database = type(sonder.database)(settings.database_url)
            try:
                await Imports(database, settings.files_dir).load(OWNER, saved)

                assert await whys(Sonder(settings, database)) == before
            finally:
                await database.close()

    journey(steps)
