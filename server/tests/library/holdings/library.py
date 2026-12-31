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


# The import's own notes of what came in stay behind: the notes themselves are
# exported, and a backup of the database keeps these.
HOLDING = Holding(
    exported=frozenset({"image"}),
    left_out=frozenset({"import_run", "imported_file"}),
    write=write,
)
