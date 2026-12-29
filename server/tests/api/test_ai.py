"""Saving and removing API keys through the web API."""

import logging
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from sonder.settings import Settings
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

KEY = "sk-ant-pretend-0123456789-abcdWXYZ"


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    with two_signed_in_accounts() as settings:
        secret_file = settings.files_dir / "secret" / "ai-keys.key"
        yield settings.model_copy(update={"secret_file": secret_file})


@pytest.fixture
def client(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, MINE)


@pytest.fixture
def stranger(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, THEIRS)


def test_keys_1_a_key_never_comes_back(
    client: TestClient, stranger: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)

    saved = client.put("/ai/keys/anthropic", json={"key": f" {KEY}\n"})
    replies = [
        saved,
        client.get("/ai/settings"),
        client.get("/export/json"),
        client.get("/export/markdown"),
    ]

    assert saved.json() == {"company": "anthropic", "last_four": "WXYZ"}
    assert all(KEY.encode() not in reply.content for reply in replies)
    assert KEY not in caplog.text
    assert stranger.get("/ai/settings").json()["keys"] == []
    assert stranger.post("/ai/keys/anthropic/test").status_code == 404
    assert stranger.delete("/ai/keys/anthropic").status_code == 204
    assert client.get("/ai/settings").json()["keys"] == [saved.json()]
    assert client.delete("/ai/keys/anthropic").status_code == 204
    assert client.get("/ai/settings").json()["keys"] == []


@pytest.mark.parametrize(
    "body",
    [
        {"key": KEY[:8]},
        {"key": f"{KEY} {KEY}"},
        {"key": [KEY]},
        {"apikey": KEY},
        {"key": KEY, "note": KEY},
    ],
)
def test_keys_1_a_refused_key_is_not_quoted_back(
    client: TestClient, body: dict[str, object]
) -> None:
    refused = client.put("/ai/keys/anthropic", json=body)

    assert refused.status_code == 422
    assert KEY[:8] not in refused.text


def test_a_key_is_not_taken_for_a_model_name(client: TestClient) -> None:
    refused = client.put("/ai/settings", json={"company": "anthropic", "model": KEY})

    assert refused.status_code == 422
    assert KEY not in refused.text


def test_you_are_told_what_was_spent_and_the_cap(client: TestClient) -> None:
    spending = client.get("/ai/spending").json()

    assert spending["cap_microdollars"] == 5_000_000
    assert (spending["spent_microdollars"], spending["paused"]) == (0, False)


def test_a_model_without_a_price_cannot_be_chosen(client: TestClient) -> None:
    choice = {"company": "anthropic", "model": "claude-new-9"}

    assert client.put("/ai/settings", json=choice).status_code == 422
