"""GRPH-1: a note with 3,000 links, among 5,000 notes and 30,000 links."""

import gc
import json
import random
import time
from collections.abc import Iterator
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from tests.two_accounts import MINE, signed_in, two_signed_in_accounts

pytestmark = [pytest.mark.integration, pytest.mark.speed]

NOTES = 5_000
LINKS = 30_000
OF_THE_MIDDLE = 3_000


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    with two_signed_in_accounts() as settings:
        yield settings


@pytest.fixture
def client(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, MINE)


def filled(settings: Settings) -> UUID:
    """Made-up notes and links put straight in. Gives the note with 3,000 links."""
    made = random.Random(1)  # noqa: S311 -- the same made-up graph each run
    notes = [UUID(int=made.getrandbits(128)) for _ in range(NOTES)]
    middle, others = notes[0], notes[1:]
    ends = [(middle, other) for other in others[:OF_THE_MIDDLE]]
    ends += [tuple(made.sample(others, 2)) for _ in range(LINKS - OF_THE_MIDDLE)]
    rows = [
        {"id": uuid4(), "from_id": a, "to_id": b, "origin": made.choice(("you", "ai"))}
        for a, b in ends
    ]
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.begin() as connection:
        # Skips the database's row checks, which take a minute at this size and
        # have nothing to find: every made-up note is in real life.
        connection.execute(text("SET LOCAL session_replication_role = replica"))
        connection.execute(
            text("INSERT INTO object (id, owner_id) VALUES (:id, 1)"),
            [{"id": note} for note in notes],
        )
        versions = [{"id": uuid4(), "note": note} for note in notes]
        connection.execute(
            text(
                "INSERT INTO object_version (id, object_id, number, content) "
                "VALUES (:id, :note, 1, CAST(:content AS jsonb))"
            ),
            [{**row, "content": json.dumps({"type": "doc"})} for row in versions],
        )
        connection.execute(
            text(
                "INSERT INTO passage (object_id, id, position, text, changed_in_id) "
                "VALUES (:note, :passage, 0, 'A made-up note about rivers', :id)"
            ),
            [{**row, "passage": uuid4()} for row in versions],
        )
        connection.execute(
            text(
                "INSERT INTO link (id, owner_id, from_id, to_id, kind, origin, "
                "review_state) VALUES (:id, 1, :from_id, :to_id, 'relates_to', "
                ":origin, 'accepted')"
            ),
            rows,
        )
        connection.execute(text("ANALYZE"))
    engine.dispose()
    return middle


def test_grph_1_a_note_with_3000_links_is_quick(
    client: TestClient, two_accounts: Settings
) -> None:
    middle = filled(two_accounts)

    # So that the clock does not pay for the thousands of rows made above.
    gc.collect()
    started = time.perf_counter()
    reply = client.get(f"/notes/{middle}/near")
    took = time.perf_counter() - started

    print(f"{took:.3f} seconds, {len(reply.content)} bytes")
    assert reply.status_code == 200
    graph = reply.json()
    assert len(graph["notes"]) == 500
    assert graph["total"] > OF_THE_MIDDLE
    assert graph["next"] == 499
    assert took < 0.5
