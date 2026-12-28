"""Spaces through the running app, with two accounts."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import JsonValue
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from tests.notes.builders import new_note
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

OFF = {"status": False, "timeline": False}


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


def new_space(
    client: TestClient, template: str = "blank", name: str = "Novel"
) -> dict[str, JsonValue]:
    sent = {"id": str(uuid4()), "name": name, "template": template}
    reply = client.post("/spaces", json=sent)
    assert reply.status_code == 201
    return reply.json()


def written(client: TestClient, words: str = "A note") -> str:
    note = new_note((uuid4(), words))
    assert client.post("/notes", json=note.model_dump(mode="json")).is_success
    return str(note.note_id)


def type_names(client: TestClient) -> list[str]:
    return [kind["name"] for kind in client.get("/note-types").json()]


def block_names(client: TestClient, space: dict[str, JsonValue]) -> list[str]:
    names = {kind["id"]: kind["name"] for kind in client.get("/note-types").json()}
    found = client.get(f"/spaces/{space['id']}").json()
    return [names[block["note_type_id"]] for block in found["blocks"]]


def test_spce_3_blank_has_no_status_or_timeline_until_switched_on(
    me: TestClient,
) -> None:
    space = new_space(me)
    assert (space["switches"], space["blocks"]) == (OFF, [])
    assert type_names(me) == []

    on = {"status": True, "timeline": False}
    reply = me.put(f"/spaces/{space['id']}/switches", json=on)

    assert reply.json()["switches"] == on
    assert me.get(f"/spaces/{space['id']}").json()["switches"] == on


@pytest.mark.parametrize(
    ("template", "names"),
    [
        ("story", ["Character", "Place", "Plotline", "Theme"]),
        ("research", ["Question", "Source", "Claim"]),
    ],
)
def test_a_template_makes_its_types_and_blocks(
    me: TestClient, template: str, names: list[str]
) -> None:
    space = new_space(me, template)

    assert block_names(me, space) == names
    assert type_names(me) == sorted(names)
    assert space["switches"] == OFF


def test_a_type_the_owner_already_has_is_used_again(me: TestClient) -> None:
    mine = str(uuid4())
    sent = {"type_id": mine, "name": "Character"}
    assert me.post("/note-types", json=sent).is_success

    first = new_space(me, "story")
    second = new_space(me, "story")

    assert first["blocks"] == second["blocks"]
    assert block_names(me, first)[0] == "Character"
    assert mine in str(first["blocks"])
    assert len(type_names(me)) == 4


def test_a_space_is_renamed_and_needs_a_name(me: TestClient) -> None:
    space = new_space(me)
    path = f"/spaces/{space['id']}"

    reply = me.put(f"{path}/name", json={"name": "  The Salt Road "})

    assert reply.json() == space | {"name": "The Salt Road"}
    assert me.put(f"{path}/name", json={"name": "  "}).status_code == 422
    assert me.get(path).json()["name"] == "The Salt Road"


def test_sending_a_space_twice_changes_nothing(me: TestClient) -> None:
    space = new_space(me, "story")
    again = {key: space[key] for key in ("id", "name", "template")}

    assert me.post("/spaces", json=again).json() == space
    assert me.get("/spaces").json() == [space]

    other = again | {"template": "research"}
    assert me.post("/spaces", json=other).status_code == 409
    # The refused one made no types.
    assert "Question" not in type_names(me)


def test_a_note_is_in_several_spaces_and_removing_one_keeps_it(
    me: TestClient,
) -> None:
    first, second = new_space(me), new_space(me, name="Research")
    note = written(me, "Maya")
    for space in (first, second, first):
        assert me.put(f"/spaces/{space['id']}/notes/{note}").status_code == 204
    assert me.get(f"/notes/{note}/spaces").json() == [first, second]
    listed = me.get(f"/spaces/{first['id']}/notes").json()
    assert listed == [{"id": note, "name": "Maya"}]

    assert me.delete(f"/spaces/{first['id']}").status_code == 204

    assert me.get(f"/notes/{note}").is_success
    assert me.get(f"/notes/{note}/spaces").json() == [second]
    assert me.delete(f"/spaces/{second['id']}/notes/{note}").status_code == 204
    assert me.get(f"/notes/{note}/spaces").json() == []


def test_a_deleted_note_leaves_its_spaces(me: TestClient) -> None:
    space = new_space(me)
    note = written(me)
    assert me.put(f"/spaces/{space['id']}/notes/{note}").is_success

    assert me.delete(f"/notes/{note}").is_success

    assert me.get(f"/spaces/{space['id']}/notes").json() == []
    assert me.put(f"/spaces/{space['id']}/notes/{note}").status_code == 404


def test_another_account_cannot_see_or_change_a_space(
    me: TestClient, them: TestClient
) -> None:
    space = new_space(me)
    mine, theirs = written(me), written(them)
    path = f"/spaces/{space['id']}"
    assert me.put(f"{path}/notes/{mine}").is_success

    assert them.get("/spaces").json() == []
    refused = [
        them.get(path),
        them.get(f"{path}/notes"),
        them.put(f"{path}/switches", json={"status": True}),
        them.put(f"{path}/name", json={"name": "Taken"}),
        them.put(f"{path}/notes/{theirs}"),
        them.delete(f"{path}/notes/{mine}"),
        them.delete(path),
        them.get(f"/notes/{mine}/spaces"),
        me.put(f"{path}/notes/{theirs}"),
    ]

    assert [reply.status_code for reply in refused] == [404] * len(refused)
    taken = {key: space[key] for key in ("id", "name", "template")}
    assert them.post("/spaces", json=taken).status_code == 409
    assert me.get(path).json() == space
    assert len(me.get(f"{path}/notes").json()) == 1


def test_the_database_refuses_another_accounts_note(
    me: TestClient, them: TestClient, settings: Settings
) -> None:
    space = new_space(me)
    theirs = written(them)
    engine = create_engine(sqlalchemy_url(settings.database_url))
    added = text(
        "INSERT INTO space_member (space_id, object_id, owner_id) "
        "VALUES (:space, :note, 1)"
    )
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(added, {"space": space["id"], "note": theirs})
    engine.dispose()


def test_a_space_needs_a_sign_in(settings: Settings) -> None:
    for client in signed_in(settings, "no such session"):
        assert client.get("/spaces").status_code == 401
