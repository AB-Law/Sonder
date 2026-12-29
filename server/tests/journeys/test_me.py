"""Journeys for the "Me" page: from two notes to what you said about the pair."""

from collections.abc import Callable
from pathlib import Path

import pytest

from sonder.extraction.rebuild_service import RebuildState
from sonder.graph.connection_service import (
    Connection,
    ConnectionChoice,
    Connections,
    ConnectionState,
)
from sonder.library.service import ExportFormat, Exports, Imports
from tests.accounts_in_database import OTHER, OWNER, add_account
from tests.conftest import empty_database, migrate
from tests.journeys.conftest import Journey
from tests.journeys.copy_of_sonder import Sonder
from tests.journeys.reading_again import read_again, rebuilds

pytestmark = pytest.mark.integration

Run = Callable[[Journey], None]

PUT_OFF = "I keep putting off Leeds."
BOXES = "Boxes for Leeds are still empty."
CHESS = "Chess on Sunday in Madurai."
RAIN = "Rain in Madurai stopped the chess."


async def listed(sonder: Sonder) -> dict[frozenset[str], Connection]:
    """What the page lists, by the two paragraphs it quotes from."""
    found: dict[frozenset[str], Connection] = {}
    for one in await Connections(sonder.database).listed(OWNER):
        names = frozenset(note.name for note in one.notes)
        found[names] = one
    return found


async def answer_both(sonder: Sonder) -> None:
    """Keep the pair about Leeds and reject the one about Madurai."""
    page = Connections(sonder.database)
    pairs = await listed(sonder)
    leeds, madurai = frozenset((PUT_OFF, BOXES)), frozenset((CHESS, RAIN))
    await page.choose(OWNER, pairs[leeds].connection_id, ConnectionChoice.KEPT)
    await page.choose(OWNER, pairs[madurai].connection_id, ConnectionChoice.REJECTED)


async def only_the_kept_one(sonder: Sonder) -> None:
    pairs = await listed(sonder)
    assert pairs[frozenset((PUT_OFF, BOXES))].state is ConnectionState.KEPT
    assert frozenset((CHESS, RAIN)) not in pairs


async def write_two_pairs(sonder: Sonder) -> None:
    for words in (PUT_OFF, BOXES, CHESS, RAIN):
        await sonder.write(words)
    await sonder.work()


def test_m1_keep_and_reject_survive_edits_and_a_rebuild(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        await write_two_pairs(sonder)
        await answer_both(sonder)
        boxes = (await listed(sonder))[frozenset((PUT_OFF, BOXES))]
        (edited,) = [n.note_id for n in boxes.notes if n.name == BOXES]

        await sonder.rewrite(edited, BOXES, "Still.")
        await sonder.work()
        await only_the_kept_one(sonder)

        assert await read_again(sonder) is RebuildState.READY
        await rebuilds(sonder).accept(OWNER)
        await sonder.work()
        await only_the_kept_one(sonder)

    journey(steps)


def test_m2_journal_pages_are_connected_at_home(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        await sonder.add_key()
        await sonder.journal(PUT_OFF)
        await sonder.write(BOXES)

        await sonder.work()

        assert frozenset(
            note.quote for one in (await listed(sonder)).values() for note in one.notes
        ) == {"Leeds"}
        assert PUT_OFF not in sonder.companies.model.all_text()
        local = [said.task for said in sonder.ollama.model.received]
        assert "find_connections" in local

    journey(steps)


def test_m3_your_answers_survive_export_and_import(
    journey: Run, tmp_path: Path
) -> None:
    async def steps(sonder: Sonder) -> None:
        await write_two_pairs(sonder)
        await answer_both(sonder)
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
                await only_the_kept_one(restored)
                await restored.work()
                await only_the_kept_one(restored)
            finally:
                await database.close()

    journey(steps)


def test_m4_another_account_sees_no_connections(journey: Run) -> None:
    async def steps(sonder: Sonder) -> None:
        await write_two_pairs(sonder)

        assert await listed(sonder) != {}
        assert await Connections(sonder.database).listed(OTHER) == ()

    journey(steps)
