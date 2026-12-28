"""Creating, saving and reading notes through the web API."""

import json
from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from sonder.settings import Settings
from tests.notes.builders import document
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    with two_signed_in_accounts() as settings:
        yield settings


@pytest.fixture
def client(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, MINE)


@pytest.fixture
def stranger(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, THEIRS)


def new_note(words: str) -> dict[str, object]:
    return {
        "note_id": str(uuid4()),
        "version_id": str(uuid4()),
        "content": document((uuid4(), words)),
    }


def edit(based_on_id: object, words: str) -> dict[str, object]:
    return {
        "version_id": str(uuid4()),
        "based_on_id": based_on_id,
        "content": document((uuid4(), words)),
    }


def test_a_note_is_created_saved_and_read(client: TestClient) -> None:
    sent = new_note("first")
    path = f"/notes/{sent['note_id']}"

    created = client.post("/notes", json=sent)
    saved = client.post(f"{path}/versions", json=edit(sent["version_id"], "second"))
    note = client.get(path).json()
    first = client.get(f"{path}/versions/{sent['version_id']}").json()

    assert (created.status_code, saved.status_code) == (201, 200)
    assert saved.json()["unseen"] is None
    assert note["paragraphs"][0]["text"] == "second"
    assert note["version"] == saved.json()["version"]
    assert first["content"] == sent["content"]


def test_save_3_the_same_change_sent_twice_is_stored_once(client: TestClient) -> None:
    sent = new_note("first")
    path = f"/notes/{sent['note_id']}/versions"
    change = edit(sent["version_id"], "second")

    created = client.post("/notes", json=sent)
    again = client.post("/notes", json=sent)
    saved = client.post(path, json=change)
    resent = client.post(path, json=change)

    assert created.json() == again.json()
    assert saved.json() == resent.json()
    assert resent.json()["version"]["number"] == 2


def test_saving_from_a_stale_version_returns_both_texts(client: TestClient) -> None:
    sent = new_note("first")
    path = f"/notes/{sent['note_id']}/versions"
    client.post("/notes", json=sent)
    client.post(path, json=edit(sent["version_id"], "from the laptop"))

    stale = client.post(path, json=edit(sent["version_id"], "from the phone"))

    assert stale.status_code == 200
    body = stale.json()
    assert body["version"]["content"]["content"][0]["content"][0]["text"] == (
        "from the phone"
    )
    assert body["unseen"]["content"]["content"][0]["content"][0]["text"] == (
        "from the laptop"
    )


def test_another_account_cannot_read_or_change_a_note(
    client: TestClient, stranger: TestClient
) -> None:
    sent = new_note("private")
    path = f"/notes/{sent['note_id']}"
    client.post("/notes", json=sent)

    replies = [
        stranger.get(path),
        stranger.get(f"{path}/versions/{sent['version_id']}"),
        stranger.post(f"{path}/versions", json=edit(sent["version_id"], "theirs")),
        stranger.post("/notes", json=sent),
    ]

    assert [reply.status_code for reply in replies] == [404, 404, 404, 409]
    assert all("private" not in reply.text for reply in replies)
    assert client.get(path).json()["paragraphs"][0]["text"] == "private"


def test_refused_requests_say_why_without_repeating_the_writing(
    client: TestClient,
) -> None:
    sent = new_note("secret words")
    path = f"/notes/{sent['note_id']}"
    client.post("/notes", json=sent)

    missing = client.get(f"/notes/{uuid4()}")
    reused = client.post("/notes", json=sent | {"content": document()})
    unknown = client.post(f"{path}/versions", json=edit(str(uuid4()), "secret words"))
    unreadable = client.post(
        "/notes", json=new_note("x") | {"content": {"secret words": 1}}
    )

    replies = [missing, reused, unknown, unreadable]
    assert [reply.status_code for reply in replies] == [404, 409, 409, 422]
    assert all("secret" not in reply.text for reply in replies)


def test_versions_are_listed_and_one_is_restored(client: TestClient) -> None:
    sent = new_note("first")
    path = f"/notes/{sent['note_id']}/versions"
    client.post("/notes", json=sent)
    second = edit(sent["version_id"], "second")
    client.post(path, json=second)
    restoring = {"version_id": str(uuid4()), "based_on_id": second["version_id"]}

    restored = client.post(f"{path}/{sent['version_id']}/restore", json=restoring)
    listed = client.get(path).json()

    assert restored.json()["version"]["content"] == sent["content"]
    assert [one["id"] for one in listed] == [
        restoring["version_id"],
        second["version_id"],
        sent["version_id"],
    ]
    assert "content" not in listed[0]
    assert client.get(f"/notes/{uuid4()}/versions").status_code == 404


def test_two_versions_are_offered_and_one_is_kept(
    client: TestClient, stranger: TestClient
) -> None:
    sent = new_note("first")
    path = f"/notes/{sent['note_id']}"
    client.post("/notes", json=sent)
    client.post(f"{path}/versions", json=edit(sent["version_id"], "laptop"))
    client.post(f"{path}/versions", json=edit(sent["version_id"], "phone"))
    found = client.get(f"{path}/conflict").json()
    choice = {
        "latest_id": found["latest"]["id"],
        "other_id": found["other"]["id"],
        "keep_id": found["other"]["id"],
        "version_id": str(uuid4()),
    }

    assert stranger.get(f"{path}/conflict").status_code == 404
    assert stranger.post(f"{path}/conflict", json=choice).status_code == 404
    kept = client.post(f"{path}/conflict", json=choice)
    other = client.post(f"{path}/conflict", json=choice | {"keep_id": str(uuid4())})

    assert kept.json()["content"] == found["other"]["content"]
    assert other.status_code == 409
    assert client.get(f"{path}/conflict").json() is None


@pytest.mark.parametrize("words", ["a\x00b", "half \ud83d"])
def test_a_character_that_cannot_be_stored_is_refused_clearly(
    client: TestClient, words: str
) -> None:
    sent = new_note("first")
    path = f"/notes/{sent['note_id']}/versions"
    client.post("/notes", json=sent)
    bad = new_note(words)
    # Written as escapes, as a browser would send half a character.
    headers = {"content-type": "application/json"}

    replies = [
        client.post("/notes", content=json.dumps(bad), headers=headers),
        client.post(
            path,
            content=json.dumps(edit(sent["version_id"], words)),
            headers=headers,
        ),
        client.post("/inbox", content=json.dumps(bad), headers=headers),
    ]

    assert [reply.status_code for reply in replies] == [422, 422, 422]
    assert all("hidden character" in reply.text for reply in replies)
