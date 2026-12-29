"""Export through the running app, with two accounts."""

from collections.abc import Iterator
from io import BytesIO
from uuid import uuid4
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from pydantic import JsonValue
from sqlalchemy import create_engine, text

from sonder.accounts.tokens import token_hash
from sonder.ai_gateway import tables as ai_tables
from sonder.database.service import Base, sqlalchemy_url
from sonder.extraction import tables as job_tables
from sonder.library.service import Export
from sonder.settings import Settings
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

PNG = b"\x89PNG\r\n\x1a\n" + b"a picture"
# Hindi, Tamil and emoji, including one made of several code points.
WORDS = "नमस्ते दुनिया வணக்கம் உலகம் 👩🏽‍💻🌻"
HASH = "$argon2id$v=19$secret-hash-of-the-password"


@pytest.fixture(scope="module")
def settings() -> Iterator[Settings]:
    with two_signed_in_accounts() as database:
        engine = create_engine(sqlalchemy_url(database.database_url))
        with engine.begin() as connection:
            connection.execute(
                text("UPDATE account SET password_hash = :h"), {"h": HASH}
            )
        engine.dispose()
        yield database


@pytest.fixture
def me(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, MINE)


@pytest.fixture
def them(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, THEIRS)


def paragraph(words: str) -> dict[str, JsonValue]:
    return {
        "type": "paragraph",
        "attrs": {"id": str(uuid4())},
        "content": [{"type": "text", "text": words}],
    }


def new_note(client: TestClient, *blocks: JsonValue) -> str:
    note_id = str(uuid4())
    body = {
        "note_id": note_id,
        "version_id": str(uuid4()),
        "content": {"type": "doc", "content": list(blocks)},
    }
    assert client.post("/notes", json=body).status_code == 201
    return note_id


def download(client: TestClient, kind: str) -> dict[str, bytes]:
    reply = client.get(f"/export/{kind}")
    assert reply.status_code == 200
    assert reply.headers["content-type"] == "application/zip"
    assert f'filename="sonder-{kind}-' in reply.headers["content-disposition"]
    with ZipFile(BytesIO(reply.content)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def export_of(client: TestClient) -> Export:
    return Export.model_validate_json(download(client, "json")["sonder.json"])


def write_a_book_note(me: TestClient) -> tuple[str, str, str]:
    """A note with a picture, a link, a type, a value and a tag."""
    image = str(uuid4())
    picture: JsonValue = {"type": "noteImage", "attrs": {"imageId": image, "alt": "x"}}
    note = new_note(me, paragraph(WORDS), picture)
    assert me.put(f"/notes/{note}/images/{image}", content=PNG).status_code == 204
    target = new_note(me, paragraph("Other note"))
    link = {"link_id": str(uuid4()), "from_note_id": note, "to_note_id": target}
    assert me.post("/links", json=link).status_code == 201
    field = {"id": str(uuid4()), "name": "Author", "kind": "text"}
    kind = {"type_id": str(uuid4()), "name": "Book", "fields": [field]}
    assert me.post("/note-types", json=kind).status_code == 201
    me.put(f"/notes/{note}/type", json={"type_id": kind["type_id"]})
    values = {"values": {field["id"]: "கல்கி"}}
    assert me.patch(f"/notes/{note}/properties", json=values).status_code == 200
    tag = {"id": str(uuid4()), "name": "Ideas"}
    assert me.post("/tags", json=tag).status_code == 201
    assert me.put(f"/tags/{tag['id']}/notes/{note}").status_code == 204
    return note, target, image


def test_everything_written_is_in_both_exports(me: TestClient) -> None:
    note, target, image = write_a_book_note(me)
    found = me.post("/search", json={"words": "வணக்கம்"})
    assert note in found.text

    export = export_of(me)
    folder = download(me, "markdown")

    kept = {str(n.id): n for n in export.notes.notes}[note]
    assert kept.passages[0].text == WORDS
    assert str(kept.versions[0].content).count("नमस्ते") == 1
    assert [str(x.to_note_id) for x in export.graph.links] == [target]
    assert [t.name for t in export.notes.tags] == ["Ideas"]
    assert [str(i.id) for i in export.images] == [image]
    assert download(me, "json")[f"images/{image}.png"] == PNG

    page = folder[f"notes/{WORDS}.md"].decode()
    assert page.startswith(f"---\nid: {note}\n")
    assert 'type: "Book"\nfields:\n  "Author": "கல்கி"\ntags: ["Ideas"]\n' in page
    assert f"\n{WORDS}\n\n![x](../images/{image}.png)\n" in page
    assert "- Relates to: [Other note](Other%20note.md)" in page
    assert folder[f"images/{image}.png"] == PNG


def test_journal_pages_and_inbox_have_their_own_folders(me: TestClient) -> None:
    assert me.put(
        "/preferences", json={"time_zone": "UTC", "theme": "system"}
    ).is_success
    assert me.put("/daily-pages/2026-12-01").is_success
    capture = {
        "note_id": str(uuid4()),
        "version_id": str(uuid4()),
        "content": {"type": "doc", "content": [paragraph("Buy milk")]},
    }
    assert me.post("/inbox", json=capture).is_success

    files = download(me, "markdown")

    assert "journal/2026-12-01.md" in files
    assert "inbox/Buy milk.md" in files


def test_another_account_gets_none_of_it(me: TestClient, them: TestClient) -> None:
    note = new_note(me, paragraph("Only mine"))
    theirs = new_note(them, paragraph("Only theirs"))

    for kind in ("json", "markdown"):
        everything = b"".join(download(them, kind).values())
        assert b"Only mine" not in everything
        assert note.encode() not in everything
        assert PNG not in everything
    assert [str(n.id) for n in export_of(them).notes.notes] == [theirs]


def test_no_password_hash_or_sign_in_is_in_an_export(me: TestClient) -> None:
    secrets = (HASH.encode(), token_hash(MINE).hex().encode(), MINE.encode())

    for kind in ("json", "markdown"):
        everything = b"".join(download(me, kind).values())
        assert not [secret for secret in secrets if secret in everything]


def test_a_missing_picture_is_said_so(me: TestClient, settings: Settings) -> None:
    image = str(uuid4())
    picture: JsonValue = {"type": "noteImage", "attrs": {"imageId": image, "alt": "y"}}
    note = new_note(me, paragraph("Lost picture"), picture)
    me.put(f"/notes/{note}/images/{image}", content=PNG)
    next(settings.files_dir.glob(f"*/{image}")).unlink()

    record = {str(i.id): i for i in export_of(me).images}[image]
    page = download(me, "markdown")["notes/Lost picture.md"].decode()

    assert record.file is None
    assert "*Missing picture: y*" in page


def test_export_needs_a_sign_in(settings: Settings) -> None:
    for client in signed_in(settings, "no such session"):
        assert client.get("/export/json").status_code == 401
        assert client.get("/export/markdown").status_code == 401


# The tables of what a person writes, all of which an export must read.
EXPORTED = {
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
    "link",
    "map_position",
    "entity",
    "mention",
    "decision",
    "image",
    "space",
    "space_member",
    "timeline_event",
}
# Who may sign in. Never exported.
# Deleted IDs guard against late saves here. A new Sonder has none to guard.
# The record of AI calls is spending on this copy, and holds none of the writing.
# AI jobs are queued again after an import, with `cli.queue_ai`.
LEFT_OUT = {
    "account",
    "sign_in",
    "deleted_note",
    "ai_call",
    "ai_job",
    "ai_setting",
    "ai_key",
}


def test_a_new_table_is_not_left_out_by_mistake() -> None:
    """Add a new table to the export, or say here why it is left out."""
    assert ai_tables.AiCallRow.__tablename__ in LEFT_OUT
    assert job_tables.AiJobRow.__tablename__ in LEFT_OUT
    assert set(Base.metadata.tables) == EXPORTED | LEFT_OUT
