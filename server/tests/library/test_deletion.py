"""Deleting a note for good (HIST-2), through the app on a real database."""

import asyncio
from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from sonder.worker.app import run_worker
from tests.notes.builders import document
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

PNG = b"\x89PNG\r\n\x1a\n" + b"a picture"
# Every column that can name a note or hold its words.
NOTE_COLUMNS = (
    ("object", "id"),
    ("object_version", "object_id"),
    ("passage", "object_id"),
    ("field_value", "object_id"),
    ("note_group_member", "object_id"),
    ("daily_page", "note_id"),
    ("inbox_note", "note_id"),
    ("link", "from_id"),
    ("link", "to_id"),
    ("map_position", "map_note_id"),
    ("map_position", "note_id"),
    ("image", "note_id"),
)


@pytest.fixture(scope="module")
def settings() -> Iterator[Settings]:
    with two_signed_in_accounts() as database:
        yield database


@pytest.fixture
def me(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, MINE)


@pytest.fixture
def them(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, THEIRS)


def new(words: str) -> dict[str, object]:
    return {
        "note_id": str(uuid4()),
        "version_id": str(uuid4()),
        "content": document((uuid4(), words)),
    }


def stored(client: TestClient, words: str = "A secret") -> str:
    note = new(words)
    assert client.post("/notes", json=note).status_code == 201
    return str(note["note_id"])


def link(client: TestClient, source: str, target: str) -> None:
    sent = {"link_id": str(uuid4()), "from_note_id": source, "to_note_id": target}
    assert client.post("/links", json=sent).status_code == 201


def add_image(client: TestClient, note_id: str) -> str:
    image_id = str(uuid4())
    url = f"/notes/{note_id}/images/{image_id}"
    assert client.put(url, content=PNG).status_code == 204
    return image_id


def rows_naming(settings: Settings, note_id: str) -> list[str]:
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.connect() as connection:
        found = [
            f"{table}.{column}"
            for table, column in NOTE_COLUMNS
            if connection.scalar(
                # The names come from the list above, never from input.
                text(f"SELECT count(*) FROM {table} WHERE {column} = :id"),  # noqa: S608
                {"id": note_id},
            )
        ]
    engine.dispose()
    return found


def run_jobs(settings: Settings) -> None:
    asyncio.run(asyncio.wait_for(run_worker(settings, wait=False), 30))


def test_hist_2_nothing_of_a_deleted_note_remains(
    me: TestClient, settings: Settings
) -> None:
    note, other = stored(me, "Zebra crossing"), stored(me, "Kept")
    link(me, note, other)
    link(me, other, note)
    box = {"x": 1, "y": 2}
    assert me.put(f"/notes/{note}/map/{other}", json=box).status_code < 300
    assert me.put(f"/notes/{other}/map/{note}", json=box).status_code < 300
    image = add_image(me, note)
    closed = {"setting": "no_ai"}
    assert me.put(f"/notes/{note}/privacy", json=closed).is_success
    assert rows_naming(settings, note)

    assert me.delete(f"/notes/{note}").status_code == 204
    run_jobs(settings)

    assert rows_naming(settings, note) == []
    assert me.get(f"/notes/{note}").status_code == 404
    assert me.get(f"/images/{image}").status_code == 404
    assert [path.name for path in settings.files_dir.rglob(image)] == []
    assert me.post("/search", json={"words": "Zebra"}).json()["notes"] == []
    assert me.get(f"/notes/{other}").status_code == 200


def test_a_change_sent_late_does_not_bring_the_note_back(
    me: TestClient, settings: Settings
) -> None:
    note = new("Written offline")
    assert me.post("/notes", json=note).status_code == 201
    note_id = note["note_id"]

    assert me.delete(f"/notes/{note_id}").status_code == 204
    assert me.delete(f"/notes/{note_id}").status_code == 204  # Sent twice.

    edit = {
        "version_id": str(uuid4()),
        "based_on_id": note["version_id"],
        "content": note["content"],
    }
    assert me.post("/notes", json=note).status_code == 404
    assert me.post(f"/notes/{note_id}/versions", json=edit).status_code == 404
    assert rows_naming(settings, str(note_id)) == []


def test_another_account_cannot_delete_my_note(
    me: TestClient, them: TestClient
) -> None:
    note = stored(me)

    assert them.delete(f"/notes/{note}").status_code == 404
    assert me.get(f"/notes/{note}").status_code == 200

    assert me.delete(f"/notes/{note}").status_code == 204
    assert them.delete(f"/notes/{note}").status_code == 404


def test_a_picture_copied_into_another_note_stays(
    me: TestClient, settings: Settings
) -> None:
    first = stored(me)
    image = add_image(me, first)
    copy = new("Holds a copy")
    paragraph = {"type": "noteImage", "attrs": {"imageId": image}}
    content = document((uuid4(), "Holds a copy"))
    blocks = content["content"]
    assert isinstance(blocks, list)
    copy["content"] = {"type": "doc", "content": [*blocks, paragraph]}
    assert me.post("/notes", json=copy).status_code == 201

    assert me.delete(f"/notes/{first}").status_code == 204
    run_jobs(settings)

    assert me.get(f"/images/{image}").content == PNG
    assert me.delete(f"/notes/{copy['note_id']}").status_code == 204
    assert me.get(f"/images/{image}").status_code == 404
