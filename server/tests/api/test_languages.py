"""SAVE-8: every character written survives a save, a search and an export."""

import unicodedata
from collections.abc import Iterator
from io import BytesIO
from uuid import uuid4
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from sonder.library.service import Export
from sonder.notes.service import Note, TextMatch
from sonder.settings import Settings
from tests.notes.builders import document
from tests.two_accounts import MINE, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

# Each line with a word to search for. The accents of the last are kept apart
# from their letters, as some keyboards send them.
LINES = (
    ("हिन्दी में क्षत्रिय श्रृंगार और ज्ञान", "क्षत्रिय"),
    ("தமிழ் மொழியில் ஸ்ரீ கொஞ்சம்", "ஸ்ரீ"),
    ("Emoji 👩🏽‍💻 👨‍👩‍👧‍👦 🇮🇳 1️⃣ and 𠜎", "𠜎"),
    (unicodedata.normalize("NFD", "crème brûlée"), "brûlée"),
)


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    with two_signed_in_accounts() as settings:
        yield settings


@pytest.fixture(scope="module")
def client(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, MINE)


@pytest.fixture(scope="module")
def note_id(client: TestClient) -> str:
    sent = {
        "note_id": str(uuid4()),
        "version_id": str(uuid4()),
        "content": document(*((uuid4(), words) for words, _ in LINES)),
    }
    assert client.post("/notes", json=sent).status_code == 201
    return str(sent["note_id"])


def exported(client: TestClient, kind: str) -> dict[str, str]:
    reply = client.get(f"/export/{kind}")
    with ZipFile(BytesIO(reply.content)) as archive:
        return {name: archive.read(name).decode() for name in archive.namelist()}


def test_it_reads_back_as_written(client: TestClient, note_id: str) -> None:
    note = Note.model_validate(client.get(f"/notes/{note_id}").json())

    assert [p.text for p in note.paragraphs] == [words for words, _ in LINES]


@pytest.mark.parametrize(("words", "term"), LINES)
def test_search_finds_it(
    client: TestClient, note_id: str, words: str, term: str
) -> None:
    found = client.post("/search", json={"words": term}).json()["notes"]

    matches = [TextMatch.model_validate(one) for one in found]
    assert [(str(m.note_id), m.snippet) for m in matches] == [(note_id, words)]


def test_the_json_export_has_every_character(client: TestClient, note_id: str) -> None:
    export = Export.model_validate_json(exported(client, "json")["sonder.json"])

    (note,) = (one for one in export.notes.notes if str(one.id) == note_id)
    assert [p.text for p in note.passages] == [words for words, _ in LINES]


def test_the_markdown_export_has_every_character(
    client: TestClient, note_id: str
) -> None:
    ((name, text),) = exported(client, "markdown").items()

    assert name == f"notes/{LINES[0][0]}.md"
    assert all(words in text for words, _ in LINES)
