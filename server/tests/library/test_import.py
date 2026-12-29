"""Loading a JSON export into an empty Sonder."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from uuid import uuid4
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from pydantic import JsonValue

from sonder.api.app import create_app
from sonder.cli import import_json
from sonder.library.service import Export
from sonder.settings import Settings
from tests.conftest import empty_database, migrate
from tests.library.found_items import add_found_items
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

PNG = b"\x89PNG\r\n\x1a\n" + b"a picture"
WORDS = "नमस्ते दुनिया வணக்கம் 👩🏽‍💻"
PASSWORD = "correct horse battery"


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


def write_everything(client: TestClient, settings: Settings) -> None:
    """At least one row in every table that is exported."""
    image, removed = str(uuid4()), str(uuid4())
    picture: JsonValue = {"type": "noteImage", "attrs": {"imageId": image, "alt": "x"}}
    note = new_note(client, paragraph(WORDS), paragraph("Gone", removed), picture)
    assert client.put(f"/notes/{note}/images/{image}", content=PNG).is_success
    first = client.get(f"/notes/{note}").json()["version"]["id"]
    change = {
        "version_id": str(uuid4()),
        "based_on_id": first,
        "content": document(paragraph(WORDS), picture),
    }
    assert client.post(f"/notes/{note}/versions", json=change).is_success
    _choose_between_two(client, note, first, document(paragraph(WORDS), picture))
    said = str(uuid4())
    other = new_note(client, paragraph("Other note", said))
    add_found_items(settings, other, said)
    _link_and_close(client, note, other)
    stars = str(uuid4())
    field = {"id": stars, "name": "Stars", "kind": "choice", "choices": ["5"]}
    kind = {"type_id": str(uuid4()), "name": "Book", "fields": [field]}
    assert client.post("/note-types", json=kind).is_success
    client.put(f"/notes/{note}/type", json={"type_id": kind["type_id"]})
    values = {"values": {stars: "5"}}
    assert client.patch(f"/notes/{note}/properties", json=values).is_success
    # The value stays when the note goes back to being a plain one.
    assert client.put(f"/notes/{note}/type", json={"type_id": None}).is_success
    for group in ("tags", "collections"):
        made = {"id": str(uuid4()), "name": "Ideas"}
        assert client.post(f"/{group}", json=made).is_success
        assert client.put(f"/{group}/{made['id']}/notes/{note}").is_success
    preferences = {"time_zone": "UTC", "theme": "system"}
    assert client.put("/preferences", json=preferences).is_success
    assert client.put("/daily-pages/2026-12-01").is_success
    new_note(client, paragraph("Buy milk"), to="/inbox")
    _fill_spaces(client, note)


def _fill_spaces(client: TestClient, note: str) -> None:
    space = {"id": str(uuid4()), "name": "Reading", "template": "research"}
    assert client.post("/spaces", json=space).is_success
    assert client.put(f"/spaces/{space['id']}/notes/{note}").is_success
    switches = {"status": True, "timeline": False}
    assert client.put(f"/spaces/{space['id']}/switches", json=switches).is_success
    canon = {"status": "canon"}
    path = f"/spaces/{space['id']}/notes/{note}/status"
    assert client.put(path, json=canon).is_success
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


def _link_and_close(client: TestClient, note: str, other: str) -> None:
    """A link, a place on the map and a privacy setting."""
    link = {"link_id": str(uuid4()), "from_note_id": note, "to_note_id": other}
    assert client.post("/links", json=link).is_success
    place = {"x": 1.5, "y": -2}
    assert client.put(f"/notes/{note}/map/{other}", json=place).is_success
    closed = {"setting": "no_ai"}
    assert client.put(f"/notes/{note}/privacy", json=closed).is_success


def _choose_between_two(
    client: TestClient, note: str, stale: str, content: JsonValue
) -> None:
    second = {"version_id": str(uuid4()), "based_on_id": stale, "content": content}
    saved = client.post(f"/notes/{note}/versions", json=second).json()
    choice = {
        "latest_id": saved["version"]["id"],
        "other_id": saved["unseen"]["id"],
        "keep_id": saved["version"]["id"],
        "version_id": str(uuid4()),
    }
    assert client.post(f"/notes/{note}/conflict", json=choice).is_success


def download(client: TestClient) -> bytes:
    reply = client.get("/export/json")
    assert reply.status_code == 200
    return reply.content


def read(zipped: bytes) -> tuple[Export, dict[str, bytes]]:
    with ZipFile(BytesIO(zipped)) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    export = Export.model_validate_json(files.pop("sonder.json"))
    return export, files


def contents(zipped: bytes) -> tuple[Export, dict[str, bytes]]:
    """An export without the moment it was made."""
    export, files = read(zipped)
    return export.model_copy(update={"exported_at": None}), files


def rezipped(zipped: bytes, change: Callable[[dict[str, bytes]], None]) -> bytes:
    with ZipFile(BytesIO(zipped)) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    change(files)
    made = BytesIO()
    with ZipFile(made, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return made.getvalue()


@pytest.fixture(scope="module")
def exported() -> Iterator[bytes]:
    with two_signed_in_accounts() as settings:
        for client in signed_in(settings, MINE):
            write_everything(client, settings)
            yield download(client)


@pytest.fixture
def target() -> Iterator[Settings]:
    """An empty Sonder with its account made and signed in."""
    with empty_database() as settings:
        migrate(settings)
        yield settings


@pytest.fixture
def me(target: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(target)) as client:
        account = {"name": "Sam", "email": "sam@example.com", "password": PASSWORD}
        assert client.post("/auth/register", json=account).is_success
        yield client


@dataclass(frozen=True)
class Sonder:
    """The empty one to import into, and a folder to put the file in."""

    me: TestClient
    target: Settings
    folder: Path


@pytest.fixture
def sonder(me: TestClient, target: Settings, tmp_path: Path) -> Sonder:
    return Sonder(me, target, tmp_path)


def load(target: Settings, folder: Path, zipped: bytes) -> int:
    source = folder / "export.zip"
    source.write_bytes(zipped)
    return import_json.run(target, source)


def image_files(settings: Settings) -> list[Path]:
    return [path for path in settings.files_dir.rglob("*") if path.is_file()]


def test_port_1_everything_matches_after_an_import(
    me: TestClient, target: Settings, exported: bytes, tmp_path: Path
) -> None:
    before = contents(exported)
    export = before[0]
    # Guards the test itself: every kind of thing is there to be lost.
    assert len({note.world_id for note in export.notes.notes}) == 2
    assert all(dict(export.notes).values())
    assert all(dict(export.graph).values())
    assert export.images
    assert export.decisions
    assert all(space.members for space in export.spaces)
    assert [len(space.events) for space in export.spaces] == [2, 0]
    assert [space.kept_separate for space in export.spaces] == [False, True]
    assert [m.status for m in export.spaces[0].members] == ["canon"]

    assert load(target, tmp_path, exported) == 0

    assert contents(download(me)) == before
    assert me.post("/search", json={"words": "வணக்கம்"}).json() != []


def test_port_5_it_goes_only_into_an_empty_sonder(
    me: TestClient,
    target: Settings,
    exported: bytes,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    new_note(me, paragraph("Already here"))
    before = contents(download(me))

    assert load(target, tmp_path, exported) == 1

    assert "empty" in capsys.readouterr().err
    assert contents(download(me)) == before
    assert not image_files(target)


def _newer(files: dict[str, bytes]) -> None:
    files["sonder.json"] = files["sonder.json"].replace(
        b'"format_version": 1', b'"format_version": 2'
    )


def _not_sonder(files: dict[str, bytes]) -> None:
    del files["sonder.json"]


def _changed_picture(files: dict[str, bytes]) -> None:
    for name in [name for name in files if name.startswith("images/")]:
        files[name] += b"!"


def _picture_left_out(files: dict[str, bytes]) -> None:
    for name in [name for name in files if name.startswith("images/")]:
        del files[name]


def _link_from_nowhere(files: dict[str, bytes]) -> None:
    export = Export.model_validate_json(files["sonder.json"])
    lost = export.graph.links[0].model_copy(update={"from_note_id": uuid4()})
    graph = export.graph.model_copy(update={"links": (lost,)})
    changed = export.model_copy(update={"graph": graph})
    files["sonder.json"] = changed.model_dump_json(indent=1).encode()


def _value_of_no_field(files: dict[str, bytes]) -> None:
    export = Export.model_validate_json(files["sonder.json"])
    notes = export.notes.model_copy(update={"types": ()})
    changed = export.model_copy(update={"notes": notes})
    files["sonder.json"] = changed.model_dump_json(indent=1).encode()


@pytest.mark.parametrize(
    ("damage", "reason"),
    [
        (_newer, "Update Sonder"),
        (_not_sonder, "not a JSON export"),
        (_changed_picture, "damaged"),
        (_picture_left_out, "damaged"),
        (_link_from_nowhere, "damaged"),
        (_value_of_no_field, "damaged"),
    ],
)
def test_port_6_a_refused_file_leaves_nothing_behind(
    sonder: Sonder,
    exported: bytes,
    capsys: pytest.CaptureFixture[str],
    damage: Callable[[dict[str, bytes]], None],
    reason: str,
) -> None:
    empty = contents(download(sonder.me))

    assert load(sonder.target, sonder.folder, rezipped(exported, damage)) == 1

    printed = capsys.readouterr().err
    assert reason in printed
    assert WORDS not in printed
    assert contents(download(sonder.me)) == empty
    assert not image_files(sonder.target)


def test_port_7_a_failed_picture_takes_the_others_with_it(
    me: TestClient, target: Settings, exported: bytes, tmp_path: Path
) -> None:
    """The second picture is bad, after the first one's file is on disk."""

    def add_a_bad_one(files: dict[str, bytes]) -> None:
        export = Export.model_validate_json(files["sonder.json"])
        bad = export.images[0].model_copy(update={"id": uuid4(), "sha256": "0"})
        changed = export.model_copy(update={"images": (*export.images, bad)})
        files["sonder.json"] = changed.model_dump_json(indent=1).encode()

    assert load(target, tmp_path, rezipped(exported, add_a_bad_one)) == 1

    assert not image_files(target)
    assert read(download(me))[0].notes.notes == ()


def test_port_8_a_picture_missing_from_the_export_stays_recorded(
    me: TestClient,
    target: Settings,
    exported: bytes,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def mark_missing(files: dict[str, bytes]) -> None:
        export = Export.model_validate_json(files["sonder.json"])
        gone = export.images[0].model_copy(update={"file": None})
        changed = export.model_copy(update={"images": (gone,)})
        files["sonder.json"] = changed.model_dump_json(indent=1).encode()
        _picture_left_out(files)

    assert load(target, tmp_path, rezipped(exported, mark_missing)) == 0

    assert "already missing" in capsys.readouterr().out
    assert read(download(me))[0].images[0].file is None


def test_port_9_the_import_belongs_to_one_account(
    exported: bytes, tmp_path: Path
) -> None:
    with two_signed_in_accounts() as settings:
        assert load(settings, tmp_path, exported) == 0
        for them in signed_in(settings, THEIRS):
            assert read(download(them))[0].notes.notes == ()
        for mine in signed_in(settings, MINE):
            assert contents(download(mine)) == contents(exported)


def test_port_10_it_needs_an_account(
    target: Settings,
    exported: bytes,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert load(target, tmp_path, exported) == 1
    assert import_json.NO_ACCOUNT in capsys.readouterr().err


@pytest.mark.parametrize("data", [b"not a zip", b""])
def test_port_11_a_file_that_is_no_zip_is_refused(
    me: TestClient, target: Settings, tmp_path: Path, data: bytes
) -> None:
    assert load(target, tmp_path, data) == 1
