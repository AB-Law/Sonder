"""HOST-10: a hosted account cannot keep more than its limit."""

import io
from collections.abc import Iterator
from uuid import uuid4
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient

from sonder.api.app import create_app
from sonder.api.limits import MAX_BODY_BYTES
from sonder.settings import Settings
from tests.api.test_hosted import PASSWORD, invitation, join, write_note
from tests.conftest import empty_database, migrate
from tests.library.test_images import PNG
from tests.notes.builders import document

pytestmark = pytest.mark.integration

MEGABYTE = 1024 * 1024
BIG_PICTURE = PNG + bytes(2 * MEGABYTE)


@pytest.fixture
def hosted(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Settings]:
    with empty_database() as settings:
        migrate(settings)
        files = tmp_path_factory.mktemp("files")
        yield settings.model_copy(
            update={"hosted": True, "storage_limit_mb": 1, "files_dir": files}
        )


@pytest.fixture
def client(
    hosted: Settings, capsys: pytest.CaptureFixture[str]
) -> Iterator[TestClient]:
    with TestClient(create_app(hosted)) as app:
        join(app, "asha", invitation(hosted, capsys))
        yield app


def kept_files(settings: Settings) -> list[str]:
    return [str(path) for path in settings.files_dir.rglob("*") if path.is_file()]


def add_picture(client: TestClient, note_id: str, data: bytes) -> tuple[int, str]:
    image_id = str(uuid4())
    sent = client.put(f"/notes/{note_id}/images/{image_id}", content=data)
    return sent.status_code, image_id


def zipped(files: dict[str, str]) -> bytes:
    target = io.BytesIO()
    with ZipFile(target, "w", compression=8) as archive:
        for name, words in files.items():
            archive.writestr(name, words)
    return target.getvalue()


def import_zip(client: TestClient, data: bytes) -> int:
    return client.post("/import/folder?file_name=a.zip", content=data).status_code


def test_a_picture_past_the_limit_is_refused_and_not_stored(
    client: TestClient, hosted: Settings
) -> None:
    note_id, _ = write_note(client, "words")

    code, image_id = add_picture(client, note_id, BIG_PICTURE)

    assert code == 507
    assert client.get(f"/images/{image_id}").status_code == 404
    assert kept_files(hosted) == []
    assert add_picture(client, note_id, PNG)[0] == 204


@pytest.mark.parametrize(
    "data",
    [
        # Too big as it arrives, and small as it arrives but big unpacked.
        zipped({"a.md": "x"}) + bytes(2 * MEGABYTE),
        zipped({"a.md": "word " * 300_000, "b.md": "word " * 300_000}),
    ],
)
def test_an_import_past_the_limit_is_refused_and_not_stored(
    client: TestClient, hosted: Settings, data: bytes
) -> None:
    assert import_zip(client, data) == 507

    assert kept_files(hosted) == []
    assert client.get("/import/folder").json() is None


def test_a_full_account_can_still_read_and_delete(client: TestClient) -> None:
    note_id, version_id = write_note(client, "words")
    # Fills nearly all of the room, with one picture that still fits.
    code, _ = add_picture(client, note_id, PNG + bytes(MEGABYTE - 2000))
    assert code == 204

    change = {
        "version_id": str(uuid4()),
        "based_on_id": version_id,
        "content": document((uuid4(), "more words " * 500)),
    }
    assert client.post(f"/notes/{note_id}/versions", json=change).status_code == 507
    assert client.get(f"/notes/{note_id}").status_code == 200
    assert client.delete(f"/notes/{note_id}").status_code == 204


def test_one_account_being_full_does_not_fill_another(
    client: TestClient, hosted: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    note_id, _ = write_note(client, "words")
    assert add_picture(client, note_id, PNG + bytes(MEGABYTE - 1000))[0] == 204

    join(client, "ben", invitation(hosted, capsys))

    other, _ = write_note(client, "words")
    assert add_picture(client, other, PNG)[0] == 204


def test_a_request_too_large_to_send_is_refused(client: TestClient) -> None:
    body = b'{"content": "' + b"x" * MAX_BODY_BYTES + b'"}'

    sent = client.post(
        "/notes", content=body, headers={"Content-Type": "application/json"}
    )

    assert sent.status_code == 413


def test_your_own_copy_has_no_limit(hosted: Settings) -> None:
    own = hosted.model_copy(update={"hosted": False})
    with TestClient(create_app(own)) as app:
        sent = {"name": "a", "email": "a@example.com", "password": PASSWORD}
        assert app.post("/auth/register", json=sent).status_code == 201
        note_id, _ = write_note(app, "words")

        assert add_picture(app, note_id, BIG_PICTURE)[0] == 204
