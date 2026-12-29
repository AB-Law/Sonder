"""Keeping a space separate by copying its shared notes, or taking them out."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from pydantic import JsonValue

from sonder.settings import Settings
from tests.spaces.test_spaces import new_space
from tests.spaces.test_worlds import character, link, shared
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


def split(
    client: TestClient, space: dict[str, JsonValue], choices: dict[str, str]
) -> Response:
    return client.put(
        f"/spaces/{space['id']}/separate", json={"choices": dict(choices)}
    )


def names(client: TestClient, space: dict[str, JsonValue]) -> dict[str, str]:
    """The notes of a space: each name, with its note's ID."""
    reply = client.get(f"/spaces/{space['id']}/notes").json()
    return {note["name"]: note["id"] for note in reply}


def test_a_shared_note_is_copied_or_taken_out_in_one_go(me: TestClient) -> None:
    city, other = new_space(me, name="City research"), new_space(me, name="Allotment")
    jane, canal = character(me, city, "Jane"), character(me, city, "Canal")
    for note in (jane, canal):
        me.put(f"/spaces/{other['id']}/notes/{note}")
    before = me.get(f"/notes/{jane}").json()

    reply = split(me, city, {jane: "copy", canal: "take_out"})

    assert reply.status_code == 200
    assert reply.json()["kept_separate"] is True
    copy = names(me, city)["Jane"]
    assert copy != jane
    assert list(names(me, city)) == ["Jane"]
    assert names(me, other) == {"Jane": jane, "Canal": canal}
    assert me.get(f"/notes/{jane}").json() == before
    # A repeat of the same request makes no second copy.
    assert split(me, city, {jane: "copy"}).status_code == 200
    assert names(me, city) == {"Jane": copy}


def test_a_refused_split_changes_nothing(me: TestClient) -> None:
    city, other = new_space(me, name="City research"), new_space(me, name="Allotment")
    jane, river = character(me, city, "Jane"), character(me, city, "River")
    me.put(f"/spaces/{other['id']}/notes/{jane}")
    assert link(me, jane, river).status_code == 201
    listed = len(me.get("/notes").json()["notes"])

    reply = split(me, city, {jane: "copy"})

    # River is linked to the Jane that would stay behind.
    assert shared(reply) == {"River": ["linked"]}
    assert names(me, city) == {"Jane": jane, "River": river}
    assert len(me.get("/notes").json()["notes"]) == listed


def test_copies_are_linked_to_each_other(me: TestClient) -> None:
    city, other = new_space(me, name="City research"), new_space(me, name="Allotment")
    jane, river = character(me, city, "Jane"), character(me, city, "River")
    me.put(f"/spaces/{other['id']}/notes/{jane}")
    link(me, jane, river)

    assert split(me, city, {jane: "copy", river: "copy"}).status_code == 200

    copies = names(me, city)
    links = me.get(f"/notes/{copies['Jane']}/links").json()
    assert [one["link"]["to_note_id"] for one in links] == [copies["River"]]
    kept = me.get(f"/notes/{jane}/links").json()
    assert [one["link"]["to_note_id"] for one in kept] == [river]


def test_a_copy_of_a_journal_page_stays_private(me: TestClient) -> None:
    city = new_space(me, name="City research")
    opened = me.put("/daily-pages/2026-01-05")
    assert opened.status_code == 200, opened.text
    page = opened.json()["note"]["version"]["note_id"]
    me.put(f"/spaces/{city['id']}/notes/{page}")

    assert split(me, city, {page: "copy"}).status_code == 200

    (copy,) = names(me, city).values()
    assert copy != page
    privacy = me.get(f"/notes/{copy}/privacy").json()
    assert (privacy["place"], privacy["level"]) == ("note", "local_only")


def test_another_account_cannot_split_the_space(
    me: TestClient, them: TestClient
) -> None:
    city = new_space(me, name="City research")
    jane = character(me, city, "Jane")

    assert split(them, city, {jane: "copy"}).status_code == 404

    assert names(me, city) == {"Jane": jane}


def test_timeline_events_and_order_follow_the_copy(me: TestClient) -> None:
    city, other = new_space(me, name="City"), new_space(me, name="Allotment")
    jane, river = character(me, city, "Jane"), character(me, city, "River")
    me.put(f"/spaces/{other['id']}/notes/{jane}")
    event = {"name": "Born", "date": "1916", "note_id": jane}
    stored = me.put(f"/spaces/{city['id']}/timeline/{uuid4()}", json=event)
    assert stored.status_code == 200, stored.text

    assert split(me, city, {jane: "copy"}).status_code == 200

    copy = names(me, city)["Jane"]
    assert list(names(me, city).values()) == [copy, river]
    (kept,) = me.get(f"/spaces/{city['id']}/timeline").json()
    assert kept["note"]["id"] == copy


def test_a_copy_keeps_its_status(me: TestClient) -> None:
    city, other = new_space(me, name="City"), new_space(me, name="Allotment")
    jane = character(me, city, "Jane")
    me.put(f"/spaces/{other['id']}/notes/{jane}")
    on = {"status": True, "timeline": False}
    assert me.put(f"/spaces/{city['id']}/switches", json=on).status_code == 200
    marked = me.put(
        f"/spaces/{city['id']}/notes/{jane}/status", json={"status": "canon"}
    )
    assert marked.is_success, marked.text

    assert split(me, city, {jane: "copy"}).status_code == 200

    copy = names(me, city)["Jane"]
    labelled = me.get(f"/notes/{copy}/statuses").json()
    assert [one["status"] for one in labelled] == ["canon"]
