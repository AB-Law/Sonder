"""A space's overview blocks, through the running app, with two accounts."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import JsonValue

from sonder.settings import Settings
from tests.notes.builders import new_note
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


def new_space(client: TestClient, template: str = "story") -> str:
    sent = {"id": str(uuid4()), "name": "Novel", "template": template}
    assert client.post("/spaces", json=sent).status_code == 201
    return sent["id"]


def type_id(client: TestClient, name: str) -> str:
    types = client.get("/note-types").json()
    return next(found["id"] for found in types if found["name"] == name)


def add_note(client: TestClient, space: str, kind: str, *lines: str) -> str:
    note = new_note(*((uuid4(), line) for line in lines))
    assert client.post("/notes", json=note.model_dump(mode="json")).is_success
    path = f"/notes/{note.note_id}/type"
    chosen = {"type_id": type_id(client, kind)}
    assert client.put(path, json=chosen).is_success
    assert client.put(f"/spaces/{space}/notes/{note.note_id}").is_success
    return str(note.note_id)


def arrange(client: TestClient, space: str, *type_ids: str) -> int:
    sent = {"blocks": [{"note_type_id": key} for key in type_ids]}
    return client.put(f"/spaces/{space}/blocks", json=sent).status_code


def overview(client: TestClient, space: str) -> list[dict[str, JsonValue]]:
    reply = client.get(f"/spaces/{space}/overview")
    assert reply.status_code == 200
    return reply.json()


def shown(client: TestClient, space: str) -> list[str]:
    return [str(block["type_name"]) for block in overview(client, space)]


def test_blocks_are_added_removed_and_reordered_and_survive_a_restart(
    me: TestClient, settings: Settings
) -> None:
    space = new_space(me)
    place, theme = type_id(me, "Place"), type_id(me, "Theme")

    assert arrange(me, space, theme, place) == 200
    assert shown(me, space) == ["Theme", "Place"]
    assert arrange(me, space, place, theme, type_id(me, "Character")) == 200

    for restarted in signed_in(settings, MINE):
        assert shown(restarted, space) == ["Place", "Theme", "Character"]
    assert arrange(me, space) == 200
    assert overview(me, space) == []


def test_a_block_shows_only_its_spaces_notes_of_its_type(me: TestClient) -> None:
    space, other = new_space(me), new_space(me)
    maya = add_note(me, space, "Character", "Maya", "Keeps the salt ledger.")
    minister = add_note(me, space, "Character", "The minister")
    add_note(me, space, "Place", "Customs house")
    add_note(me, other, "Character", "Someone else's hero")
    assert arrange(me, space, type_id(me, "Character")) == 200

    [block] = overview(me, space)

    assert block["notes"] == [
        {
            "id": maya,
            "name": "Maya",
            "preview": "Keeps the salt ledger.",
            "status": None,
        },
        {"id": minister, "name": "The minister", "preview": "", "status": None},
    ]


def test_a_block_follows_its_notes(me: TestClient) -> None:
    space = new_space(me)
    note = add_note(me, space, "Character", "Maya")
    gone = add_note(me, space, "Character", "A draft")
    place = {"type_id": type_id(me, "Place")}

    assert me.put(f"/notes/{note}/type", json=place).is_success
    assert me.delete(f"/notes/{gone}").is_success

    characters, places, *_ = overview(me, space)
    assert characters["notes"] == []
    assert places["notes"] == [
        {"id": note, "name": "Maya", "preview": "", "status": None}
    ]


def test_a_type_has_one_block_at_most(me: TestClient) -> None:
    space = new_space(me)
    place = type_id(me, "Place")

    assert arrange(me, space, place, place) == 422
    assert len(overview(me, space)) == 4


def test_another_account_cannot_read_arrange_or_lend_a_type(
    me: TestClient, them: TestClient
) -> None:
    space = new_space(me)
    theirs = new_space(them, "research")
    question = type_id(them, "Question")

    assert them.get(f"/spaces/{space}/overview").status_code == 404
    assert arrange(them, space) == 404
    assert arrange(them, theirs, type_id(me, "Place")) == 404
    assert arrange(me, space, question) == 404
    assert arrange(me, space, str(uuid4())) == 404
    assert shown(me, space) == ["Character", "Place", "Plotline", "Theme"]
    assert shown(them, theirs) == ["Question", "Source", "Claim"]
