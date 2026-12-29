"""Status labels, through the running app, with two accounts."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import JsonValue

from sonder.settings import Settings
from tests.spaces.test_overview import add_note, arrange, new_space, overview, type_id
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration


@pytest.fixture
def settings() -> Iterator[Settings]:
    with two_signed_in_accounts() as database:
        yield database


@pytest.fixture
def me(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, MINE)


@pytest.fixture
def them(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, THEIRS)


def switch(client: TestClient, space: str, *, labels: bool) -> None:
    sent = {"status": labels, "timeline": False}
    assert client.put(f"/spaces/{space}/switches", json=sent).is_success


def mark(client: TestClient, space: str, note: str, status: str) -> int:
    path = f"/spaces/{space}/notes/{note}/status"
    return client.put(path, json={"status": status}).status_code


def of_note(client: TestClient, note: str) -> list[JsonValue]:
    reply = client.get(f"/notes/{note}/statuses")
    assert reply.status_code == 200
    return [each["status"] for each in reply.json()]


def shown(client: TestClient, space: str) -> str:
    """The overview, as it was sent."""
    return str(overview(client, space))


def story_with_maya(client: TestClient) -> tuple[str, str]:
    space = new_space(client, "research")
    note = add_note(client, space, "Claim", "Maya")
    assert arrange(client, space, type_id(client, "Claim")) == 200
    return space, note


def test_switching_off_hides_labels_without_losing_them(me: TestClient) -> None:
    space, note = story_with_maya(me)
    switch(me, space, labels=True)
    assert of_note(me, note) == ["draft"]
    assert mark(me, space, note, "canon") == 204
    assert "'status': 'canon'" in shown(me, space)

    switch(me, space, labels=False)
    assert of_note(me, note) == []
    assert "'status': None" in shown(me, space)

    switch(me, space, labels=True)
    assert of_note(me, note) == ["canon"]


def test_each_space_has_its_own(me: TestClient) -> None:
    first, note = story_with_maya(me)
    second = new_space(me, "research")
    assert me.put(f"/spaces/{second}/notes/{note}").is_success
    switch(me, first, labels=True)
    switch(me, second, labels=True)

    assert mark(me, second, note, "discarded") == 204

    assert of_note(me, note) == ["draft", "discarded"]


def test_refuses_a_note_not_in_the_space_and_unknown_words(me: TestClient) -> None:
    space, note = story_with_maya(me)

    assert mark(me, space, str(uuid4()), "canon") == 409
    assert mark(me, space, note, "final") == 422


def test_another_account_can_neither_read_nor_set_it(
    me: TestClient, them: TestClient
) -> None:
    space, note = story_with_maya(me)
    switch(me, space, labels=True)

    assert them.get(f"/notes/{note}/statuses").status_code == 404
    assert mark(them, space, note, "canon") == 409
    assert of_note(me, note) == ["draft"]
