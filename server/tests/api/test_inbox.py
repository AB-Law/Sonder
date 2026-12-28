"""Capturing a thought through the web API."""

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


def test_a_thought_is_captured_and_stays_private(
    client: TestClient, stranger: TestClient
) -> None:
    new = new_note((uuid4(), "a thought")).model_dump(mode="json")

    captured = client.post("/inbox", json=new)

    assert captured.status_code == 201
    assert client.get(f"/notes/{new['note_id']}").status_code == 200
    assert stranger.get(f"/notes/{new['note_id']}").status_code == 404
    assert stranger.post("/inbox", json=new).status_code == 409


def test_capturing_needs_a_sign_in(two_accounts: Settings) -> None:
    for anonymous in signed_in(two_accounts, "no such token"):
        assert anonymous.post("/inbox", json={}).status_code == 401


def test_a_thought_is_listed_and_sorted_by_its_owner_only(
    client: TestClient, stranger: TestClient
) -> None:
    new = new_note((uuid4(), "to be sorted")).model_dump(mode="json")
    client.post("/inbox", json=new)
    sort = f"/inbox/{new['note_id']}/sort"

    assert stranger.get("/inbox").json() == []
    assert stranger.post(sort, json={}).status_code == 404
    listed = client.get("/inbox").json()
    assert new["note_id"] in [thought["note_id"] for thought in listed]
    assert client.post(sort, json={}).status_code == 204
    assert client.post(sort, json={}).status_code == 404
