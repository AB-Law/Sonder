"""Reading everything again, through the API."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from sonder.settings import Settings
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


def test_a_rebuild_is_started_and_thrown_away_by_its_owner_only(
    client: TestClient, stranger: TestClient
) -> None:
    assert client.get("/ai/rebuild").json()["state"] == "none"
    options = client.get("/ai/rebuild/options").json()
    assert options["cloud"] is None

    assert client.post("/ai/rebuild", json={"choice": "cloud"}).status_code == 404
    assert client.post("/ai/rebuild", json={"choice": "local"}).status_code == 204
    assert client.post("/ai/rebuild", json={"choice": "local"}).status_code == 409
    assert client.get("/ai/rebuild").json()["state"] == "reading"
    assert client.get("/ai/rebuild/comparison").status_code == 409
    assert client.post("/ai/rebuild/accept").status_code == 409

    assert stranger.get("/ai/rebuild").json()["state"] == "none"
    assert stranger.delete("/ai/rebuild").status_code == 204
    assert client.post("/ai/rebuild/go-on").status_code == 204
    assert client.get("/ai/rebuild").json()["state"] == "reading"
    assert client.delete("/ai/rebuild").status_code == 204
    assert client.get("/ai/rebuild").json()["state"] == "none"
