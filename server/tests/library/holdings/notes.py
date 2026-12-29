"""Notes, their versions, types, groups, journal pages and the Inbox."""

from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import JsonValue

from sonder.settings import Settings
from tests.library.holdings import Holding
from tests.library.writing import document, new_note, paragraph

# The import test searches for one of these words.
WORDS = "नमस्ते दुनिया வணக்கம் 👩🏽‍💻"


def write(client: TestClient, settings: Settings) -> None:
    removed = str(uuid4())
    note = new_note(client, paragraph(WORDS), paragraph("Gone", removed))
    _save_and_choose(client, note)
    closed = {"setting": "no_ai"}
    assert client.put(f"/notes/{note}/privacy", json=closed).is_success
    _give_and_take_a_type(client, note)
    for group in ("tags", "collections"):
        made = {"id": str(uuid4()), "name": "Ideas"}
        assert client.post(f"/{group}", json=made).is_success
        assert client.put(f"/{group}/{made['id']}/notes/{note}").is_success
    assert client.put("/daily-pages/2026-12-01").is_success
    new_note(client, paragraph("Buy milk"), to="/inbox")


def _save_and_choose(client: TestClient, note: str) -> None:
    """A second version, then two that disagree and a choice between them."""
    first = client.get(f"/notes/{note}").json()["version"]["id"]
    content: JsonValue = document(paragraph(WORDS))
    change = {
        "version_id": str(uuid4()),
        "based_on_id": first,
        # A paragraph ID of its own, so the two read differently.
        "content": document(paragraph(WORDS)),
    }
    assert client.post(f"/notes/{note}/versions", json=change).is_success
    stale = {"version_id": str(uuid4()), "based_on_id": first, "content": content}
    saved = client.post(f"/notes/{note}/versions", json=stale).json()
    choice = {
        "latest_id": saved["version"]["id"],
        "other_id": saved["unseen"]["id"],
        "keep_id": saved["version"]["id"],
        "version_id": str(uuid4()),
    }
    assert client.post(f"/notes/{note}/conflict", json=choice).is_success


def _give_and_take_a_type(client: TestClient, note: str) -> None:
    """The value stays when the note goes back to being a plain one."""
    stars = str(uuid4())
    field = {"id": stars, "name": "Stars", "kind": "choice", "choices": ["5"]}
    kind = {"type_id": str(uuid4()), "name": "Book", "fields": [field]}
    assert client.post("/note-types", json=kind).is_success
    client.put(f"/notes/{note}/type", json={"type_id": kind["type_id"]})
    values = {"values": {stars: "5"}}
    assert client.patch(f"/notes/{note}/properties", json=values).is_success
    assert client.put(f"/notes/{note}/type", json={"type_id": None}).is_success


HOLDING = Holding(
    exported=frozenset(
        {
            "object",
            "object_version",
            "passage",
            "conflict_choice",
            "note_type",
            "field_definition",
            "field_value",
            "note_group",
            "note_group_member",
            "daily_page",
            "inbox_note",
            "note_privacy",
        }
    ),
    # Deleted IDs guard against late saves. A new Sonder has none to guard.
    left_out=frozenset({"deleted_note"}),
    write=write,
)
