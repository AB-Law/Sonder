"""The connections of the "Me" page through the web API, with two accounts."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from sonder.settings import Settings
from tests.library.found_items import add_connection
from tests.library.writing import new_note, paragraph
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    with two_signed_in_accounts() as settings:
        yield settings


@pytest.fixture
def client(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, MINE)


@pytest.fixture
def stranger(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, THEIRS)


def test_list_keep_reject_and_take_back(
    two_accounts: Settings, client: TestClient, stranger: TestClient
) -> None:
    ends = [(str(uuid4()), str(uuid4())) for _ in range(2)]
    notes = [(new_note(client, paragraph("A note", said)), said) for said, _ in ends]
    add_connection(two_accounts, notes[0], notes[1])

    [found] = client.get("/connections").json()["connections"]
    assert found["state"] == "suggested"
    assert {x["note_id"] for x in found["notes"]} == {note for note, _ in notes}
    address = f"/connections/{found['connection_id']}"
    sources = client.get("/connections").json()["sources"]
    assert {(x["note_id"], x["kind"], x["type_name"]) for x in sources} == {
        (note, "note", None) for note, _ in notes
    }

    assert stranger.get("/connections").json()["connections"] == []
    assert stranger.get("/connections").json()["sources"] == []
    assert stranger.put(address, json={"state": "kept"}).status_code == 404

    assert client.put(address, json={"state": "kept"}).status_code == 204
    assert client.get("/connections").json()["connections"][0]["state"] == "kept"
    assert client.put(address, json={"state": "rejected"}).status_code == 204
    assert client.get("/connections").json()["connections"] == []
    assert client.put(address, json={"state": "suggested"}).status_code == 204
    assert len(client.get("/connections").json()["connections"]) == 1
    assert client.put(address, json={"state": "none"}).status_code == 422
