"""Home over 5,000 made-up notes answers in under half a second."""

import gc
import json
import time
from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from tests.two_accounts import MINE, signed_in, two_signed_in_accounts

pytestmark = [pytest.mark.integration, pytest.mark.speed]

NOTES = 5_000
# The worst case for unfinished ideas: every one of these is old enough to list.
DRAFTS = 2_000
WAITING = 500


def fill(settings: Settings) -> None:
    """Notes of one paragraph each, 30 days old, put straight in."""
    notes: list[dict[str, object]] = [
        {"id": uuid4(), "version": uuid4(), "key": uuid4(), "n": n}
        for n in range(NOTES)
    ]
    for note in notes:
        block = {"type": "paragraph", "attrs": {"id": str(note["key"])}}
        note["content"] = json.dumps({"type": "doc", "content": [block]})
    space = uuid4()
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO object (id, owner_id, created_at) "
                "VALUES (:id, 1, now() - interval '30 days')"
            ),
            notes,
        )
        connection.execute(
            text(
                "INSERT INTO object_version "
                "(id, object_id, number, content, created_at) "
                "VALUES (:version, :id, 1, CAST(:content AS jsonb), "
                "now() - interval '30 days')"
            ),
            notes,
        )
        connection.execute(
            text(
                "INSERT INTO passage (object_id, id, position, text, changed_in_id) "
                "VALUES (:id, :key, 0, 'Made-up note ' || :n, :version)"
            ),
            notes,
        )
        connection.execute(
            text(
                "INSERT INTO space "
                "(id, owner_id, name, template, has_status, has_timeline, blocks) "
                "VALUES (:id, 1, 'Big', 'blank', true, false, '[]')"
            ),
            {"id": space},
        )
        connection.execute(
            text(
                "INSERT INTO space_member (space_id, object_id, owner_id) "
                "VALUES (:space, :id, 1)"
            ),
            [{"space": space, "id": note["id"]} for note in notes[:DRAFTS]],
        )
        connection.execute(
            text("INSERT INTO inbox_note (owner_id, note_id) VALUES (1, :id)"),
            notes[-WAITING:],
        )
        connection.execute(text("ANALYZE"))
    engine.dispose()


@pytest.fixture
def client() -> Iterator[TestClient]:
    with two_signed_in_accounts() as settings:
        fill(settings)
        yield from signed_in(settings, MINE)


def test_home_over_5000_notes_is_quick(client: TestClient) -> None:
    sent = {"theme": "system", "time_zone": "Asia/Kolkata"}
    assert client.put("/preferences", json=sent).is_success

    # So that the clock does not pay for the thousands of rows made above.
    gc.collect()
    started = time.perf_counter()
    reply = client.get("/home")
    took = time.perf_counter() - started

    print(f"{took:.2f} seconds")
    assert len(reply.json()["recent"]) == 10
    assert reply.json()["unfinished"]["more"] is True
    assert took < 0.5
