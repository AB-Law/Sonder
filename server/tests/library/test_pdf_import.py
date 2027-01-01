"""Importing one PDF: PDF-1, PDF-2, and what happens to the file afterwards."""

from collections.abc import Iterator
from io import BytesIO
from uuid import UUID
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.library.folder_import_schemas import ImportReport, PdfAdded
from sonder.settings import Settings
from tests.library.pdfs import pdf
from tests.library.test_folder_import import work
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

STUDY = pdf("The heron stands in the weir.")


@pytest.fixture(scope="module")
def settings() -> Iterator[Settings]:
    with two_signed_in_accounts() as made:
        yield made


@pytest.fixture(autouse=True)
def empty(settings: Settings) -> None:
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.begin() as connection:
        connection.execute(
            text(
                "TRUNCATE object, deleted_note, import_run, procrastinate_jobs CASCADE"
            )
        )
    engine.dispose()


@pytest.fixture
def me(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, MINE)


@pytest.fixture
def them(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, THEIRS)


def send(client: TestClient, data: bytes, name: str = "river study.pdf") -> int:
    reply = client.post("/import/pdf", params={"file_name": name}, content=data)
    return reply.status_code


def added(client: TestClient) -> PdfAdded:
    report = ImportReport.model_validate(client.get("/import/folder").json())
    assert report.pdf is not None
    return report.pdf


def found(client: TestClient, words: str) -> list[str]:
    reply = client.post("/search", json={"words": words})
    return [match["note_id"] for match in reply.json()["notes"]]


def files_kept(settings: Settings) -> list[str]:
    return [path.name for path in settings.files_dir.glob("*/*")]


def test_pdf_1_the_text_is_searchable_and_the_file_opens_again(
    me: TestClient,
) -> None:
    reply = me.post(
        "/import/pdf", params={"file_name": "river study.pdf"}, content=STUDY
    )

    assert reply.status_code == 201
    made = added(me)
    # The screen shows the reply itself, so it must name the note too.
    assert reply.json()["pdf"]["name"] == made.name
    assert (made.name, made.pages, made.pages_with_text) == ("river study", 1, 1)
    assert found(me, "heron") == [str(made.note_id)]
    listed = me.get(f"/notes/{made.note_id}/files").json()
    assert [(kept["id"], kept["name"]) for kept in listed] == [
        (str(made.file_id), "river study.pdf")
    ]
    opened = me.get(f"/files/{made.file_id}")
    assert opened.content == STUDY
    assert opened.headers["content-type"] == "application/pdf"


def test_the_same_file_again_adds_nothing(me: TestClient) -> None:
    send(me, STUDY)
    first = added(me)

    assert send(me, STUDY, "a copy.pdf") == 201

    report = ImportReport.model_validate(me.get("/import/folder").json())
    assert (report.notes_added, report.already_here) == (0, 1)
    assert added(me).note_id == first.note_id


@pytest.mark.parametrize(
    ("data", "status", "words"),
    [
        (b"%PDF-1.4\ncut short", 422, "damaged"),
        (pdf(""), 422, "no text"),
    ],
)
def test_pdf_2_a_damaged_or_scanned_file_is_named_and_nothing_stays(
    me: TestClient, settings: Settings, data: bytes, status: int, words: str
) -> None:
    before = files_kept(settings)

    reply = me.post("/import/pdf", params={"file_name": "old.pdf"}, content=data)

    assert reply.status_code == status
    assert words in reply.json()["detail"]
    assert me.get("/notes").json()["notes"] == []
    assert me.get("/import/folder").json() is None
    assert files_kept(settings) == before


def test_another_account_cannot_open_or_list_the_file(
    me: TestClient, them: TestClient
) -> None:
    send(me, STUDY)
    made = added(me)

    assert them.get(f"/files/{made.file_id}").status_code == 404
    assert them.get(f"/notes/{made.note_id}/files").json() == []
    assert send(them, STUDY) == 201
    assert added(them).note_id != made.note_id


def test_deleting_the_note_removes_the_file(me: TestClient, settings: Settings) -> None:
    send(me, STUDY)
    made = added(me)

    assert me.delete(f"/notes/{made.note_id}").is_success
    work(settings)

    assert me.get(f"/files/{made.file_id}").status_code == 404
    assert str(made.file_id) not in files_kept(settings)


def exported(client: TestClient, kind: str) -> ZipFile:
    return ZipFile(BytesIO(client.get(f"/export/{kind}").content))


@pytest.mark.parametrize("kind", ["json", "markdown"])
def test_both_exports_hold_the_file(me: TestClient, kind: str) -> None:
    send(me, STUDY)
    file_id: UUID = added(me).file_id

    with exported(me, kind) as archive:
        assert archive.read(f"files/{file_id}.pdf") == STUDY
