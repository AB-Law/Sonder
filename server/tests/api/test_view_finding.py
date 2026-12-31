"""The "Find my views" switch through the web API, with two accounts (CLAM-10)."""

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


def test_the_switch_is_on_to_begin_with_and_is_each_accounts_own(
    client: TestClient, stranger: TestClient
) -> None:
    on = {"on": True, "spent_microdollars": 0}
    assert client.get("/ai/views").json() == on

    assert client.put("/ai/views", json={"on": False}).status_code == 204

    assert client.get("/ai/views").json() == {**on, "on": False}
    assert stranger.get("/ai/views").json() == on
    assert client.put("/ai/views", json={"on": True}).status_code == 204
    assert client.get("/ai/views").json() == on
