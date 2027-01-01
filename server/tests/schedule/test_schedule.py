"""The schedule: entries, turning it on, and that it is one account's own."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import JsonValue

from sonder.settings import Settings
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

WEEK = "/schedule?first=2026-12-01&last=2026-12-07"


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


def _timed(title: str, starts: str, ends: str) -> dict[str, JsonValue]:
    return {"day": "2026-12-02", "starts": starts, "ends": ends, "title": title}


def _titles(client: TestClient) -> list[str]:
    return [entry["title"] for entry in client.get(WEEK).json()["entries"]]


def test_it_starts_off_and_can_be_turned_on(me: TestClient) -> None:
    assert me.get(WEEK).json() == {"shown": False, "entries": []}
    assert me.put("/schedule/shown", json={"shown": True}).status_code == 204
    assert me.get(WEEK).json()["shown"] is True


def test_all_day_comes_first_then_by_start(me: TestClient) -> None:
    me.put(f"/schedule/{uuid4()}", json=_timed("Lunch", "13:00", "14:00"))
    me.put(f"/schedule/{uuid4()}", json=_timed("Write", "09:00", "11:00"))
    me.put(f"/schedule/{uuid4()}", json={"day": "2026-12-02", "title": "Away"})

    assert _titles(me) == ["Away", "Write", "Lunch"]


def test_sending_an_entry_again_changes_it(me: TestClient) -> None:
    address = f"/schedule/{uuid4()}"
    me.put(address, json=_timed("Call", "09:00", "10:00"))
    moved = {"day": "2026-12-03", "title": "Call the museum"}
    assert me.put(address, json=moved).is_success

    (entry,) = me.get(WEEK).json()["entries"]
    assert (entry["day"], entry["starts"], entry["title"]) == (
        "2026-12-03",
        None,
        "Call the museum",
    )
    assert me.delete(address).status_code == 204
    assert me.delete(address).status_code == 404
    assert _titles(me) == []


@pytest.mark.parametrize(
    "refused",
    [
        _timed("Backwards", "10:00", "09:00"),
        _timed("Zoned", "09:00+05:30", "10:00+05:30"),
        {"day": "2026-12-02", "starts": "09:00", "title": "No end"},
        {"day": "2026-12-02", "title": "   "},
        {"day": "2026-12-02", "title": "x" * 201},
    ],
)
def test_an_entry_that_makes_no_sense_is_refused(
    me: TestClient, refused: JsonValue
) -> None:
    assert me.put(f"/schedule/{uuid4()}", json=refused).status_code == 422
    assert _titles(me) == []


def test_another_account_cannot_see_or_change_an_entry(
    me: TestClient, them: TestClient
) -> None:
    address = f"/schedule/{uuid4()}"
    me.put(address, json=_timed("Mine", "09:00", "10:00"))
    me.put("/schedule/shown", json={"shown": True})

    assert them.get(WEEK).json() == {"shown": False, "entries": []}
    assert them.put(address, json=_timed("Taken", "09:00", "10:00")).status_code == 409
    assert them.delete(address).status_code == 404
    assert _titles(me) == ["Mine"]


def test_a_range_longer_than_two_months_is_refused(me: TestClient) -> None:
    long = me.get("/schedule?first=2026-01-01&last=2026-12-31")
    assert long.status_code == 422


def test_previews_show_how_each_written_day_begins(
    me: TestClient, them: TestClient
) -> None:
    page = me.put("/daily-pages/2026-12-02").json()["note"]["version"]
    paragraph = {
        "type": "paragraph",
        "attrs": {"id": str(uuid4())},
        "content": [{"type": "text", "text": "Rain all day. " * 40}],
    }
    change = {
        "version_id": str(uuid4()),
        "based_on_id": page["id"],
        "content": {"type": "doc", "content": [paragraph]},
    }
    assert me.post(f"/notes/{page['note_id']}/versions", json=change).is_success
    me.put("/daily-pages/2026-12-03")
    asked = "/daily-pages/previews?first=2026-12-01&last=2026-12-07"

    (found,) = me.get(asked).json()["days"]
    assert found["day"] == "2026-12-02"
    assert found["line"].startswith("Rain all day.")
    assert len(found["line"]) == 160
    assert them.get(asked).json() == {"days": []}
