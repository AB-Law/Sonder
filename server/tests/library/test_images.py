"""Images through the running app, with two accounts."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from sonder.library.service import MAX_IMAGE_BYTES
from sonder.settings import Settings
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

PNG = b"\x89PNG\r\n\x1a\n" + b"a picture"


@pytest.fixture(scope="module")
def settings() -> Iterator[Settings]:
    with two_signed_in_accounts() as database:
        yield database


@pytest.fixture
def me(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, MINE)


@pytest.fixture
def them(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, THEIRS)


def new_note(client: TestClient) -> str:
    note_id = str(uuid4())
    paragraph: dict[str, object] = {"type": "paragraph", "attrs": {"id": str(uuid4())}}
    body = {
        "note_id": note_id,
        "version_id": str(uuid4()),
        "content": {"type": "doc", "content": [paragraph]},
    }
    assert client.post("/notes", json=body).status_code == 201
    return note_id


def put(client: TestClient, note_id: str, image_id: str, data: bytes) -> int:
    url = f"/notes/{note_id}/images/{image_id}"
    return client.put(url, content=data).status_code


def test_an_image_is_kept_and_read_back(me: TestClient, settings: Settings) -> None:
    note, image = new_note(me), str(uuid4())

    assert put(me, note, image, PNG) == 204
    assert put(me, note, image, PNG) == 204  # Sent twice, kept once.

    read = me.get(f"/images/{image}")
    assert (read.status_code, read.content) == (200, PNG)
    assert read.headers["content-type"] == "image/png"
    assert read.headers["x-content-type-options"] == "nosniff"
    assert [file.name for file in settings.files_dir.glob(f"*/{image}*")] == [image]


def test_another_account_cannot_open_or_add_to_it(
    me: TestClient, them: TestClient
) -> None:
    note, image = new_note(me), str(uuid4())
    put(me, note, image, PNG)

    assert them.get(f"/images/{image}").status_code == 404
    assert put(them, note, str(uuid4()), PNG) == 404
    # Nor can they take its ID for a note of their own.
    assert put(them, new_note(them), image, PNG) == 409
    assert me.get(f"/images/{image}").content == PNG


def test_an_id_is_not_reused_for_another_file(me: TestClient) -> None:
    note, image = new_note(me), str(uuid4())
    put(me, note, image, PNG)

    assert put(me, note, image, PNG + b"!") == 409
    assert me.get(f"/images/{image}").content == PNG


@pytest.mark.parametrize(
    ("data", "status"),
    [(b"not an image", 415), (PNG + bytes(MAX_IMAGE_BYTES), 413)],
)
def test_a_refused_file_is_not_kept(me: TestClient, data: bytes, status: int) -> None:
    image = str(uuid4())

    assert put(me, new_note(me), image, data) == status
    assert me.get(f"/images/{image}").status_code == 404


def test_nothing_opens_without_signing_in(settings: Settings) -> None:
    for client in signed_in(settings, "no such session"):
        assert client.get(f"/images/{uuid4()}").status_code == 401
