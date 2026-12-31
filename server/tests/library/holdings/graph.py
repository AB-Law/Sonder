"""Links, maps and what AI found."""

from uuid import uuid4

from fastapi.testclient import TestClient

from sonder.settings import Settings
from tests.library.found_items import (
    add_connection,
    add_contradiction,
    add_found_items,
    add_view,
)
from tests.library.holdings import Holding
from tests.library.writing import new_note, paragraph


def write(client: TestClient, settings: Settings) -> None:
    linked = str(uuid4())
    note = new_note(client, paragraph("Linked note", linked))
    said = str(uuid4())
    other = new_note(client, paragraph("Other note", said))
    add_found_items(settings, other, said)
    add_connection(settings, (note, linked), (other, said))
    add_view(settings, other, said)
    add_contradiction(settings, (note, linked), (other, said))
    link = {"link_id": str(uuid4()), "from_note_id": note, "to_note_id": other}
    assert client.post("/links", json=link).is_success
    place = {"x": 1.5, "y": -2}
    assert client.put(f"/notes/{note}/map/{other}", json=place).is_success


HOLDING = Holding(
    exported=frozenset(
        {
            "link",
            "map_position",
            "entity",
            "mention",
            "decision",
            "suggestion",
            "connection",
            "stated_view",
            "contradiction",
        }
    ),
    # A new set of AI results is not finished. Only the current one is exported.
    left_out=frozenset({"ai_set"}),
    write=write,
)
