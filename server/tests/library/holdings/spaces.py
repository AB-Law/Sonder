"""Spaces, what is filed in them, and their timelines."""

from uuid import uuid4

from fastapi.testclient import TestClient

from sonder.settings import Settings
from tests.library.holdings import Holding
from tests.library.writing import new_note, paragraph


def write(client: TestClient, settings: Settings) -> None:
    note = new_note(client, paragraph("Filed note"))
    space = {
        "id": str(uuid4()),
        "name": "Reading",
        "template": "research",
        "description": "Books I mean to finish.",
    }
    assert client.post("/spaces", json=space).is_success
    assert client.put(f"/spaces/{space['id']}/notes/{note}").is_success
    switches = {"status": True, "timeline": False}
    assert client.put(f"/spaces/{space['id']}/switches", json=switches).is_success
    path = f"/spaces/{space['id']}/notes/{note}/status"
    assert client.put(path, json={"status": "canon"}).is_success
    _fill_timeline(client, space["id"], note)
    _fill_separate_space(client, note)


def _fill_timeline(client: TestClient, space: str, note: str) -> None:
    coup, march = str(uuid4()), str(uuid4())
    path = f"/spaces/{space}/timeline"
    first = {"name": "Coup", "date": "1912", "note_id": note}
    assert client.put(f"{path}/{coup}", json=first).is_success
    place = {"side": "after", "anchor_id": coup, "words": "that winter"}
    second = {"name": "March", "placement": place}
    assert client.put(f"{path}/{march}", json=second).is_success


def _fill_separate_space(client: TestClient, real: str) -> None:
    """A story, with its own world and a character based on a real note."""
    story = {"id": str(uuid4()), "name": "Novel", "template": "story"}
    assert client.post("/spaces", json=story).is_success
    character = new_note(client, paragraph("Maya"))
    assert client.put(f"/spaces/{story['id']}/notes/{character}").is_success
    link = {
        "link_id": str(uuid4()),
        "from_note_id": character,
        "to_note_id": real,
        "kind": "based_on",
    }
    assert client.post("/links", json=link).is_success


HOLDING = Holding(
    exported=frozenset({"space", "space_member", "timeline_event"}), write=write
)
