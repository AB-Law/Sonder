"""Images in notes."""

from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import JsonValue

from sonder.settings import Settings
from tests.library.holdings import Holding
from tests.library.writing import new_note

PNG = b"\x89PNG\r\n\x1a\n" + b"a picture"


def write(client: TestClient, settings: Settings) -> None:
    image = str(uuid4())
    picture: JsonValue = {"type": "noteImage", "attrs": {"imageId": image, "alt": "x"}}
    note = new_note(client, picture)
    assert client.put(f"/notes/{note}/images/{image}", content=PNG).is_success


HOLDING = Holding(exported=frozenset({"image"}), write=write)
