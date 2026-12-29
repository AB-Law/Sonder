"""Putting a note into a space, from the Inbox or from the note itself."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import JsonValue

from sonder.settings import Settings
from tests.notes.builders import new_note
from tests.spaces.test_spaces import new_space, written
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


def captured(client: TestClient, words: str = "a thought") -> str:
    new = new_note((uuid4(), words))
    assert client.post("/inbox", json=new.model_dump(mode="json")).is_success
    return str(new.note_id)


def waiting(client: TestClient) -> list[str]:
    return [thought["note_id"] for thought in client.get("/inbox").json()]


def spaces_of(client: TestClient, note: str) -> list[str]:
    return [space["name"] for space in client.get(f"/notes/{note}/spaces").json()]


def put(client: TestClient, space: dict[str, JsonValue], note: str) -> int:
    return client.put(f"/spaces/{space['id']}/notes/{note}").status_code


def move(client: TestClient, space: dict[str, JsonValue], note: str) -> int:
    path = f"/spaces/{space['id']}/notes/{note}"
    return client.put(path, params={"move": True}).status_code


def test_inbx_2_sorted_into_a_story_it_keeps_its_words_and_history(
    me: TestClient,
) -> None:
    story = new_space(me, "story", "The Salt Road")
    note = captured(me, "the order was never read")
    before = me.get(f"/notes/{note}").json()
    history = me.get(f"/notes/{note}/versions").json()

    sorted_ = me.post(f"/inbox/{note}/sort", json={"space_id": story["id"]})

    assert sorted_.status_code == 204
    assert waiting(me) == []
    assert me.get(f"/notes/{note}").json() == before
    assert me.get(f"/notes/{note}/versions").json() == history
    assert spaces_of(me, note) == ["The Salt Road"]
    # It is in the story's world now: a real-life note cannot be linked to it.
    real = written(me, "a real river")
    link = {
        "link_id": str(uuid4()),
        "from_note_id": note,
        "to_note_id": real,
        "kind": "relates_to",
    }
    assert me.post("/links", json=link).status_code == 409


def test_a_space_that_is_not_there_leaves_the_thought_waiting(
    me: TestClient, them: TestClient
) -> None:
    theirs = new_space(them)
    note = captured(me)
    title = {"words": "A title", "version_id": str(uuid4())}
    title["paragraph_id"] = str(uuid4())
    before = me.get(f"/notes/{note}").json()

    for space_id in (theirs["id"], str(uuid4())):
        sent = {"space_id": space_id, "title": title}
        assert me.post(f"/inbox/{note}/sort", json=sent).status_code == 404

    assert waiting(me) == [note]
    assert me.get(f"/notes/{note}").json() == before


def test_moving_into_a_separate_space_leaves_the_others(me: TestClient) -> None:
    research = new_space(me, name="City research")
    story = new_space(me, "story", "The Salt Road")
    note = written(me)
    assert put(me, research, note) == 204
    # Without saying so, nothing is taken out of anywhere.
    assert put(me, story, note) == 409

    assert move(me, story, note) == 204

    assert spaces_of(me, note) == ["The Salt Road"]


def test_a_refused_move_takes_the_note_out_of_nothing(me: TestClient) -> None:
    research = new_space(me, name="City research")
    story = new_space(me, "story", "The Salt Road")
    note, other = written(me), written(me, "another")
    assert put(me, research, note) == 204
    link = {
        "link_id": str(uuid4()),
        "from_note_id": note,
        "to_note_id": other,
        "kind": "relates_to",
    }
    assert me.post("/links", json=link).is_success

    assert move(me, story, note) == 409

    assert spaces_of(me, note) == ["City research"]


def test_another_account_cannot_move_a_note(me: TestClient, them: TestClient) -> None:
    research = new_space(me, name="City research")
    note = written(me)
    assert put(me, research, note) == 204
    story = new_space(them, "story")

    assert move(them, story, note) == 404

    assert spaces_of(me, note) == ["City research"]
