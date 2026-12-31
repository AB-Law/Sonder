"""Loading a JSON export into an empty Sonder."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from uuid import uuid4
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from sonder.api.app import create_app
from sonder.cli import account_choice, import_json
from sonder.library.service import Export
from sonder.settings import Settings
from tests.conftest import empty_database, migrate
from tests.library.holdings import holdings
from tests.library.holdings.notes import WORDS
from tests.library.writing import new_note, paragraph
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

PASSWORD = "correct horse battery"


def write_everything(client: TestClient, settings: Settings) -> None:
    """At least one row in every table that is exported."""
    for holding in holdings():
        holding.write(client, settings)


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


def load(
    target: Settings, folder: Path, zipped: bytes, email: str | None = None
) -> int:
    source = folder / "export.zip"
    source.write_bytes(zipped)
    return import_json.run(target, source, email)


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
    assert me.post("/search", json={"words": "வணக்கம்"}).json()["notes"] != []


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
        assert load(settings, tmp_path, exported, "1@example.com") == 0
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
    assert account_choice.NO_ACCOUNT in capsys.readouterr().err


@pytest.mark.parametrize("data", [b"not a zip", b""])
def test_port_11_a_file_that_is_no_zip_is_refused(
    me: TestClient, target: Settings, tmp_path: Path, data: bytes
) -> None:
    assert load(target, tmp_path, data) == 1
