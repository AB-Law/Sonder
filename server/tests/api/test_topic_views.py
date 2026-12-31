"""CL-2: views on one topic through the web API, with two accounts."""

from collections.abc import Iterator
from uuid import uuid4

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


def test_a_note_with_no_views_lists_none(client: TestClient) -> None:
    assert client.get(f"/notes/{uuid4()}/views").json() == []


def test_an_unknown_view_cannot_be_rejected_or_taken_back(
    client: TestClient, stranger: TestClient
) -> None:
    route = f"/views/{uuid4()}/rejection"

    assert client.post(route).status_code == 404
    assert client.delete(route).status_code == 404
    assert stranger.post(route).status_code == 404
