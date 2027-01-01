"""Renaming and deleting a note type."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from sonder.settings import Settings
from tests.notes.builders import new_note
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def settings() -> Iterator[Settings]:
    with two_signed_in_accounts() as made:
        yield made


@pytest.fixture
def me(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, MINE)


@pytest.fixture
def them(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, THEIRS)


def new_type(client: TestClient, *fields: str) -> tuple[str, str]:
    """The ID and name of a new type with text fields."""
    type_id, name = str(uuid4()), f"Book {uuid4()}"
    body = {
        "type_id": type_id,
        "name": name,
        "fields": [{"id": str(uuid4()), "name": f, "kind": "text"} for f in fields],
    }
    assert client.post("/note-types", json=body).status_code == 201
    return type_id, name


def names(client: TestClient) -> dict[str, str]:
    return {kind["id"]: kind["name"] for kind in client.get("/note-types").json()}


def test_a_type_can_be_renamed_to_a_free_name(me: TestClient, them: TestClient) -> None:
    type_id, name = new_type(me)
    _, taken = new_type(me)
    path = f"/note-types/{type_id}"

    assert them.patch(path, json={"name": "Mine now"}).status_code == 404
    assert me.patch(path, json={"name": taken}).status_code == 409
    assert me.patch(path, json={"name": name}).status_code == 200
    assert me.patch(path, json={"name": f"New {name}"}).status_code == 200
    assert names(me)[type_id] == f"New {name}"


def test_deleting_a_type_keeps_its_notes_and_takes_its_blocks(
    me: TestClient, them: TestClient
) -> None:
    type_id, _ = new_type(me, "Author")
    other, _ = new_type(me)
    [field] = next(
        kind["fields"] for kind in me.get("/note-types").json() if kind["id"] == type_id
    )
    note = new_note((uuid4(), "Kept words"))
    note_id, space_id = str(note.note_id), str(uuid4())
    assert me.post("/notes", json=note.model_dump(mode="json")).is_success
    me.put(f"/notes/{note_id}/type", json={"type_id": type_id})
    me.patch(f"/notes/{note_id}/properties", json={"values": {field["id"]: "Ann"}})
    me.post("/spaces", json={"id": space_id, "name": "Shelf", "template": "blank"})
    blocks = [{"note_type_id": type_id}, {"note_type_id": other}]
    assert (
        me.put(f"/spaces/{space_id}/blocks", json={"blocks": blocks}).status_code == 200
    )

    assert them.delete(f"/note-types/{type_id}").status_code == 404
    assert me.delete(f"/note-types/{type_id}").status_code == 204

    assert type_id not in names(me)
    properties = me.get(f"/notes/{note_id}/properties").json()
    assert (properties["type_id"], properties["values"]) == (None, {})
    assert "Kept words" in me.get(f"/notes/{note_id}").text
    overview = me.get(f"/spaces/{space_id}/overview").json()
    assert [block["note_type_id"] for block in overview] == [other]
    assert me.delete(f"/note-types/{type_id}").status_code == 404
