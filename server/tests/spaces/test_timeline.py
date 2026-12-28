"""A space's timeline through the running app, with two accounts."""

from collections.abc import Iterator
from uuid import UUID, uuid4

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


def new_space(client: TestClient, template: str = "blank") -> str:
    sent = {"id": str(uuid4()), "name": "Novel", "template": template}
    assert client.post("/spaces", json=sent).status_code == 201
    return sent["id"]


def note_in(client: TestClient, space: str, words: str) -> str:
    note = new_note((uuid4(), words))
    assert client.post("/notes", json=note.model_dump(mode="json")).is_success
    assert client.put(f"/spaces/{space}/notes/{note.note_id}").is_success
    return str(note.note_id)


def save(
    client: TestClient, space: str, event: UUID | str, **details: JsonValue
) -> int:
    path = f"/spaces/{space}/timeline/{event}"
    return client.put(path, json={"name": "Event", **details}).status_code


def after(anchor: UUID | str, words: str | None = None) -> dict[str, JsonValue]:
    return {"side": "after", "anchor_id": str(anchor), "words": words}


def listed(client: TestClient, space: str) -> list[dict[str, JsonValue]]:
    reply = client.get(f"/spaces/{space}/timeline")
    assert reply.status_code == 200
    return reply.json()


def names(client: TestClient, space: str) -> list[str]:
    return [str(event["name"]) for event in listed(client, space)]


def two_events(client: TestClient, space: str) -> tuple[str, str]:
    coup, march = str(uuid4()), str(uuid4())
    assert save(client, space, coup, name="Coup", date="1912") == 200
    assert save(client, space, march, name="March", placement=after(coup)) == 200
    return coup, march


def test_stor_7_is_kept_as_told_and_survives_a_restart(
    me: TestClient, settings: Settings
) -> None:
    space = new_space(me)
    coup, march = str(uuid4()), str(uuid4())
    note = note_in(me, space, "The winter march")
    place = after(coup, "the winter after the coup")
    assert save(me, space, coup, name="Coup", date="1912-10-14") == 200
    for _ in range(2):  # Sent twice, it is there once.
        assert (
            save(me, space, march, name="March", placement=place, note_id=note) == 200
        )

    for restarted in signed_in(settings, MINE):
        assert listed(restarted, space)[1:] == [
            {
                "id": march,
                "name": "March",
                "date": None,
                "placement": place,
                "note": {"id": note, "name": "The winter march"},
            }
        ]


def test_stor_7_a_circle_is_refused_and_changes_nothing(me: TestClient) -> None:
    space = new_space(me)
    coup, march = two_events(me, space)
    before = listed(me, space)

    assert save(me, space, coup, name="Coup", placement=after(march)) == 409
    assert save(me, space, march, name="March", placement=after(march)) == 409
    assert listed(me, space) == before


def test_an_event_that_places_others_stays_until_they_move(me: TestClient) -> None:
    space = new_space(me)
    coup, march = two_events(me, space)

    assert me.delete(f"/spaces/{space}/timeline/{coup}").status_code == 409
    assert save(me, space, march, name="March", date="1913") == 200
    assert me.delete(f"/spaces/{space}/timeline/{coup}").status_code == 204
    assert me.delete(f"/spaces/{space}/timeline/{coup}").status_code == 204
    assert names(me, space) == ["March"]


def test_an_event_outlives_its_note_leaving_or_being_deleted(me: TestClient) -> None:
    space = new_space(me)
    left, gone = note_in(me, space, "Leaves"), note_in(me, space, "Deleted")
    assert save(me, space, uuid4(), date="0001", note_id=left) == 200
    assert save(me, space, uuid4(), date="2", note_id=gone) == 422
    assert save(me, space, uuid4(), date="0002", note_id=gone) == 200

    assert me.delete(f"/spaces/{space}/notes/{left}").is_success
    assert me.delete(f"/notes/{gone}").is_success

    assert [event["note"] for event in listed(me, space)] == [None, None]


def test_only_this_spaces_events_and_notes_can_be_named(me: TestClient) -> None:
    space, other = new_space(me), new_space(me)
    coup, _ = two_events(me, other)
    note = note_in(me, other, "Elsewhere")

    assert save(me, space, uuid4(), placement=after(coup)) == 404
    assert save(me, space, uuid4(), date="1912", note_id=note) == 409
    assert listed(me, space) == []


def test_another_account_cannot_read_or_change_a_timeline(
    me: TestClient, them: TestClient
) -> None:
    space, theirs = new_space(me), new_space(them)
    coup, march = two_events(me, space)
    note = note_in(me, space, "Mine")

    assert them.get(f"/spaces/{space}/timeline").status_code == 404
    assert save(them, space, coup, date="2000") == 404
    assert them.delete(f"/spaces/{space}/timeline/{march}").status_code == 404
    assert save(them, theirs, uuid4(), placement=after(coup)) == 404
    assert save(them, theirs, uuid4(), date="2000", note_id=note) == 409
    assert names(me, space) == ["Coup", "March"]


def test_removing_a_space_removes_its_timeline(me: TestClient) -> None:
    space = new_space(me)
    two_events(me, space)

    assert me.delete(f"/spaces/{space}").status_code == 204
    assert me.get(f"/spaces/{space}/timeline").status_code == 404
