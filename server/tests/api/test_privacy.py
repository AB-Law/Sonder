"""Choosing who may read a note through the web API."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from sonder.settings import Settings
from tests.notes.builders import new_note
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


def test_the_owner_alone_sees_and_chooses(
    client: TestClient, stranger: TestClient
) -> None:
    new = new_note((uuid4(), "a story")).model_dump(mode="json")
    client.post("/notes", json=new)
    address = f"/notes/{new['note_id']}/privacy"

    assert client.get(address).json() == {
        "setting": "default",
        "level": "cloud_allowed",
        "place": "note",
        "held_back": [],
    }
    assert client.put(address, json={"setting": "no_ai"}).json() == {
        "setting": "no_ai",
        "level": "no_ai",
        "place": "note",
        "held_back": [],
    }
    assert stranger.get(address).status_code == 404
    assert stranger.put(address, json={"setting": "default"}).status_code == 404
    assert client.get(address).json()["setting"] == "no_ai"
    assert client.put(address, json={"setting": "public"}).status_code == 422
