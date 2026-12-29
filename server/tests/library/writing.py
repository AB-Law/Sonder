"""Writes notes through the API, for the export and import tests."""

from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import JsonValue


def paragraph(words: str, paragraph_id: str | None = None) -> dict[str, JsonValue]:
    return {
        "type": "paragraph",
        "attrs": {"id": paragraph_id or str(uuid4())},
        "content": [{"type": "text", "text": words}],
    }


def document(*blocks: JsonValue) -> dict[str, JsonValue]:
    return {"type": "doc", "content": list(blocks)}


def new_note(client: TestClient, *blocks: JsonValue, to: str = "/notes") -> str:
    note_id = str(uuid4())
    body = {
        "note_id": note_id,
        "version_id": str(uuid4()),
        "content": document(*blocks),
    }
    assert client.post(to, json=body).is_success
    return note_id
