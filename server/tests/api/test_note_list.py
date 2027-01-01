"""The list of notes, through the running app."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from tests.notes.builders import new_note

pytestmark = pytest.mark.integration

ACCOUNT = {
    "name": "Test",
    "email": "test@example.com",
    "password": "a long test password",
}


def test_notes_are_listed_a_page_at_a_time(client: TestClient) -> None:
    client.post("/auth/register", json=ACCOUNT)
    for words in ("First", "Second"):
        note = new_note((uuid4(), words))
        client.post("/notes", json=note.model_dump(mode="json"))

    first = client.get("/notes", params={"limit": 1, "type": "none"}).json()
    rest = client.get("/notes", params={"limit": 1, "after": first["next"]}).json()

    assert [note["name"] for note in first["notes"]] == ["Second"]
    assert [note["name"] for note in rest["notes"]] == ["First"]


@pytest.mark.parametrize(
    "params", [{"after": "nonsense"}, {"limit": 101}, {"type": "book"}]
)
def test_a_request_that_makes_no_sense_is_refused(
    client: TestClient, params: dict[str, str | int]
) -> None:
    client.post("/auth/register", json=ACCOUNT)

    assert client.get("/notes", params=params).status_code == 422


def test_the_list_needs_a_sign_in(client: TestClient) -> None:
    assert client.get("/notes").status_code == 401


def test_notes_are_found_by_name(client: TestClient) -> None:
    client.post("/auth/register", json=ACCOUNT)
    for words in ("The Salt Road", "Rivers"):
        note = new_note((uuid4(), words))
        client.post("/notes", json=note.model_dump(mode="json"))

    found = client.post("/notes/find-by-name", json={"name": "salt"}).json()
    recent = client.post("/notes/find-by-name", json={}).json()

    assert [note["name"] for note in found["notes"]] == ["The Salt Road"]
    assert [note["name"] for note in recent["notes"]] == ["Rivers", "The Salt Road"]


def test_finding_by_name_needs_a_sign_in(client: TestClient) -> None:
    assert client.post("/notes/find-by-name", json={}).status_code == 401


def test_the_list_is_narrowed_by_space_and_names_each_notes_spaces(
    client: TestClient,
) -> None:
    client.post("/auth/register", json=ACCOUNT)
    inside, outside = uuid4(), uuid4()
    for note_id, words in ((inside, "The lock"), (outside, "Loose")):
        note = new_note((note_id, words))
        client.post("/notes", json=note.model_dump(mode="json"))
    space = str(uuid4())
    story = {"id": space, "name": "River", "template": "blank"}
    assert client.post("/spaces", json=story).is_success
    listed = client.get("/notes").json()["notes"]
    lock = next(note["id"] for note in listed if note["name"] == "The lock")
    assert client.put(f"/spaces/{space}/notes/{lock}").is_success

    within = client.get("/notes", params={"space": space}).json()["notes"]
    loose = client.get("/notes", params={"space": "none"}).json()["notes"]
    (summary,) = client.get("/space-summaries").json()

    assert [(note["name"], note["spaces"]) for note in within] == [
        ("The lock", ["River"])
    ]
    assert [(note["name"], note["spaces"]) for note in loose] == [("Loose", [])]
    assert (summary["notes"], summary["latest"]) == (1, ["The lock"])
