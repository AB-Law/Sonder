"""The assistant's endpoints: what goes in, and how a refusal looks."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from sonder.settings import Settings
from tests.two_accounts import MINE, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    with two_signed_in_accounts() as settings:
        yield settings


@pytest.fixture
def client(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, MINE)


def ask(client: TestClient, **body: str) -> tuple[int, dict[str, object]]:
    reply = client.post("/assistant/ask", json={"place": "local", **body})
    return reply.status_code, reply.json()


def test_a_question_about_nothing_written_finds_nothing(client: TestClient) -> None:
    status, reply = ask(client, question="What about sailing?")

    assert status == 200
    assert (reply["outcome"], reply["points"]) == ("found_nothing", [])


def test_a_refusal_says_why(client: TestClient) -> None:
    status, reply = ask(client, question="And then?", follows=str(uuid4()))

    assert status == 409
    assert reply["reason"] == "new_conversation"


def test_a_refused_question_is_not_repeated(client: TestClient) -> None:
    reply = client.post(
        "/assistant/ask", json={"question": "Zanzibar " * 200, "place": "local"}
    )

    assert reply.status_code == 422
    assert "Zanzibar" not in reply.text


def test_no_cloud_model_is_offered_without_a_key(client: TestClient) -> None:
    models = client.get("/assistant/models").json()

    assert models["cloud"] is None
    assert models["default"] in {"local", None}
