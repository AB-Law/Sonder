"""The connections on Home, with two accounts."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from sonder.settings import Settings
from tests.library.found_items import add_connection
from tests.library.writing import new_note, paragraph
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

ON = "/home/connections?local_runs=true"
OFF = "/home/connections?local_runs=false"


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


def _connect(settings: Settings, client: TestClient) -> str:
    """Two new notes, connected. Answers the first one's ID."""
    ends: list[tuple[str, str]] = []
    for _ in range(2):
        said = str(uuid4())
        ends.append((new_note(client, paragraph("A note", said), to="/inbox"), said))
    add_connection(settings, ends[0], ends[1])
    return ends[0][0]


def _listed(client: TestClient, address: str = ON) -> list[str]:
    found = client.get(address).json()["connections"]
    return [one["connection_id"] for one in found]


def test_top_three_and_a_rejected_one_leaves(
    two_accounts: Settings, client: TestClient, stranger: TestClient
) -> None:
    """HOME-6."""
    for _ in range(4):
        _connect(two_accounts, client)
    every = [
        one["connection_id"] for one in client.get("/connections").json()["connections"]
    ]

    assert _listed(client) == every[:3]
    assert stranger.get(ON).json() == {"connections": []}

    rejected = {"state": "rejected"}
    assert client.put(f"/connections/{every[0]}", json=rejected).status_code == 204
    assert _listed(client) == every[1:4]

    # Inbox thoughts are private: without local AI only what was kept is shown.
    kept = {"state": "kept"}
    assert client.put(f"/connections/{every[3]}", json=kept).status_code == 204
    assert _listed(client, OFF) == [every[3]]
