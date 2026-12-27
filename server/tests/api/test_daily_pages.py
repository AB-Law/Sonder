"""Opening journal pages through the web API."""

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


def test_a_day_is_opened_once_and_stays_private(
    client: TestClient, stranger: TestClient
) -> None:
    first = client.put("/daily-pages/2026-03-01")
    again = client.put("/daily-pages/2026-03-01")

    assert first.status_code == 200
    assert first.json()["day"] == "2026-03-01"
    assert again.json() == first.json()
    note_id = first.json()["note"]["version"]["note_id"]
    assert stranger.get(f"/notes/{note_id}").status_code == 404
    theirs = stranger.put("/daily-pages/2026-03-01").json()
    assert theirs["note"]["version"]["note_id"] != note_id


def test_today_uses_the_saved_time_zone(client: TestClient) -> None:
    assert client.put("/daily-pages/today").status_code == 409

    client.put("/preferences", json={"theme": "system", "time_zone": "Asia/Kolkata"})
    today = client.put("/daily-pages/today")

    assert today.status_code == 200
    assert client.put(f"/daily-pages/{today.json()['day']}").json() == today.json()


def test_a_date_that_does_not_exist_is_refused(client: TestClient) -> None:
    assert client.put("/daily-pages/2026-02-30").status_code == 422


def test_only_your_own_days_with_words_are_listed(
    client: TestClient, stranger: TestClient
) -> None:
    client.put("/daily-pages/2026-04-01")  # Opened, but nothing written.
    page = client.put("/daily-pages/2026-04-02").json()["note"]["version"]
    paragraph = page["content"]["content"][0]
    paragraph["content"] = [{"type": "text", "text": "Rain all day."}]
    saved = client.post(
        f"/notes/{page['note_id']}/versions",
        json={
            "version_id": str(uuid4()),
            "based_on_id": page["id"],
            "content": page["content"],
        },
    )
    april = "/daily-pages?first=2026-04-01&last=2026-04-30"

    assert saved.status_code == 200
    assert client.get(april).json() == {"days": ["2026-04-02"]}
    assert stranger.get(april).json() == {"days": []}


@pytest.mark.parametrize(
    "days", ["first=2026-04-02&last=2026-04-01", "first=2026-01-01&last=2026-12-31"]
)
def test_a_range_backwards_or_too_long_is_refused(
    client: TestClient, days: str
) -> None:
    assert client.get(f"/daily-pages?{days}").status_code == 422
