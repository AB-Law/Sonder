"""The Home page's data: today, recent work and unfinished ideas."""

import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sonder.accounts.service import AccountId
from sonder.assistant.home_schemas import Today
from sonder.assistant.home_service import Home
from sonder.database.service import Database, sqlalchemy_url
from sonder.settings import Settings
from tests.library.writing import new_note, paragraph
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration


@pytest.fixture
def two_accounts() -> Iterator[Settings]:
    """A fresh database for each test, as Home lists everything in it."""
    with two_signed_in_accounts() as settings:
        yield settings


@pytest.fixture
def client(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, MINE)


@pytest.fixture
def stranger(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, THEIRS)


def set_time_zone(client: TestClient, name: str = "Asia/Kolkata") -> None:
    sent = {"theme": "system", "time_zone": name}
    assert client.put("/preferences", json=sent).is_success


def age(settings: Settings, note_id: str, days: int) -> None:
    """Make a note look as if it was captured and last saved that long ago."""
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.begin() as connection:
        for statement in (
            "UPDATE object SET created_at = now() - make_interval(days => :days) "
            "WHERE id = :id",
            "UPDATE object_version SET created_at = "
            "now() - make_interval(days => :days) WHERE object_id = :id",
        ):
            connection.execute(text(statement), {"days": days, "id": note_id})
    engine.dispose()


def edit(client: TestClient, note_id: str, words: str) -> None:
    latest = client.get(f"/notes/{note_id}").json()["version"]
    content = latest["content"]
    content["content"][0]["content"] = [{"type": "text", "text": words}]
    sent = {
        "version_id": str(uuid4()),
        "based_on_id": latest["id"],
        "content": content,
    }
    assert client.post(f"/notes/{note_id}/versions", json=sent).is_success


def new_space(client: TestClient, name: str, *, labels: bool = True) -> str:
    space_id = str(uuid4())
    sent = {"id": space_id, "name": name, "template": "blank"}
    assert client.post("/spaces", json=sent).is_success
    switches = {"status": labels, "timeline": False}
    assert client.put(f"/spaces/{space_id}/switches", json=switches).is_success
    return space_id


def filed(client: TestClient, space_id: str, words: str) -> str:
    note_id = new_note(client, paragraph(words))
    assert client.put(f"/spaces/{space_id}/notes/{note_id}").is_success
    return note_id


def recent(client: TestClient) -> list[str]:
    return [each["name"] for each in client.get("/home").json()["recent"]]


def unfinished(client: TestClient) -> list[str]:
    page = client.get("/home").json()["unfinished"]
    return [each["name"] for each in page["ideas"]]


def test_an_edited_old_note_moves_to_the_top(
    two_accounts: Settings, client: TestClient
) -> None:
    """HOME-1."""
    set_time_zone(client)
    old = new_note(client, paragraph("Old"))
    age(two_accounts, old, 30)
    new_note(client, paragraph("Newer"))
    assert recent(client) == ["Newer", "Old"]

    edit(client, old, "Old, again")

    assert recent(client) == ["Old, again", "Newer"]


def test_recent_work_is_ten_with_words_and_no_inbox(client: TestClient) -> None:
    set_time_zone(client)
    for number in range(12):
        new_note(client, paragraph(f"Note {number}"))
    new_note(client, paragraph("  "))
    new_note(client, paragraph("A passing thought"), to="/inbox")
    page = client.put("/daily-pages/2026-03-01").json()["note"]["version"]
    edit(client, page["note_id"], "Rain all day.")

    listed = client.get("/home").json()["recent"]

    assert [each["name"] for each in listed] == [
        "Rain all day.",
        *(f"Note {number}" for number in range(11, 2, -1)),
    ]
    assert listed[0]["journal_day"] == "2026-03-01"
    assert listed[1]["journal_day"] is None


def test_a_draft_left_for_14_days_is_unfinished_until_edited(
    two_accounts: Settings, client: TestClient
) -> None:
    """HOME-2."""
    set_time_zone(client)
    space = new_space(client, "The Glass River")
    draft = filed(client, space, "The second letter")
    age(two_accounts, draft, 13)
    assert unfinished(client) == []

    age(two_accounts, draft, 15)
    [idea] = client.get("/home").json()["unfinished"]["ideas"]
    assert (idea["name"], idea["kind"]) == ("The second letter", "draft")
    assert idea["space_name"] == "The Glass River"
    assert client.get("/home").json()["recent"][0]["space_name"] == "The Glass River"

    edit(client, draft, "The second letter, redone")
    assert unfinished(client) == []


def test_only_drafts_the_writer_can_see_as_drafts_count(
    two_accounts: Settings, client: TestClient
) -> None:
    set_time_zone(client)
    hidden = filed(client, new_space(client, "No labels", labels=False), "Unlabelled")
    space = new_space(client, "Labels")
    canon = filed(client, space, "Settled")
    path = f"/spaces/{space}/notes/{canon}/status"
    assert client.put(path, json={"status": "canon"}).is_success
    for note_id in (hidden, canon, new_note(client, paragraph("In no space"))):
        age(two_accounts, note_id, 30)

    assert unfinished(client) == []


def test_an_inbox_thought_waits_3_days_and_there_can_be_more(
    two_accounts: Settings, client: TestClient
) -> None:
    set_time_zone(client)
    for days in (2, 4, 5, 6, 7, 8, 9):
        thought = new_note(client, paragraph(f"{days} days"), to="/inbox")
        age(two_accounts, thought, days)

    first = client.get("/home").json()["unfinished"]
    rest = client.get("/home/unfinished").json()

    assert [each["name"] for each in first["ideas"]] == [
        f"{days} days" for days in (4, 5, 6, 7, 8)
    ]
    assert first["ideas"][0]["kind"] == "inbox"
    assert first["more"] is True
    assert [each["name"] for each in rest["ideas"]] == ["9 days"]
    assert rest["more"] is False


def test_another_account_and_deleted_notes_never_appear(
    two_accounts: Settings, client: TestClient, stranger: TestClient
) -> None:
    """HOME-3."""
    set_time_zone(client)
    set_time_zone(stranger)
    draft = filed(client, new_space(client, "Mine"), "My draft")
    thought = new_note(client, paragraph("My thought"), to="/inbox")
    page = client.put("/daily-pages/today").json()["note"]["version"]
    edit(client, page["note_id"], "My day")
    for note_id in (draft, thought):
        age(two_accounts, note_id, 30)

    theirs = stranger.get("/home").json()
    assert (theirs["recent"], theirs["unfinished"]["ideas"]) == ([], [])
    assert theirs["today"]["written"] is False
    assert stranger.get("/home/unfinished?skip=0").json()["ideas"] == []

    for note_id in (draft, thought, page["note_id"]):
        assert client.delete(f"/notes/{note_id}").status_code == 204
    mine = client.get("/home").json()
    assert (mine["recent"], mine["unfinished"]["ideas"]) == ([], [])
    assert mine["today"]["written"] is False


def test_home_needs_a_time_zone(client: TestClient) -> None:
    assert client.get("/home").status_code == 409


async def today_at(settings: Settings, moment: datetime) -> Today:
    database = Database(settings.database_url)
    try:
        return (await Home(database, lambda: moment).page(AccountId(1))).today
    finally:
        await database.close()


def test_each_side_of_midnight_offers_its_own_day(
    two_accounts: Settings, client: TestClient
) -> None:
    """HOME-9. Midnight in Kolkata is 18:30 UTC."""
    set_time_zone(client)

    before = asyncio.run(
        today_at(two_accounts, datetime(2026, 3, 1, 18, 29, tzinfo=UTC))
    )
    after = asyncio.run(
        today_at(two_accounts, datetime(2026, 3, 1, 18, 31, tzinfo=UTC))
    )

    assert (before.day.isoformat(), after.day.isoformat()) == (
        "2026-03-01",
        "2026-03-02",
    )
    assert not before.written
    assert not after.written
    march = "/daily-pages?first=2026-03-01&last=2026-03-02"
    assert client.get(march).json() == {"days": []}
    assert client.get("/notes").json()["notes"] == []
    assert client.get("/home").json()["recent"] == []
