"""Importing a zipped folder of Markdown, from the upload to the report."""

import asyncio
from collections.abc import Iterator, Mapping
from io import BytesIO
from uuid import UUID, uuid4
from zipfile import ZipFile, ZipInfo

import pytest
from fastapi.testclient import TestClient
from pydantic import JsonValue
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.library import folder_zip
from sonder.library.folder_import_service import ImportReport, ProblemReason
from sonder.settings import Settings
from sonder.worker.app import run_worker
from tests.library.writing import new_note, paragraph
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

ZIPPED_AT = (2023, 5, 6, 7, 8, 10)


def zipped(files: Mapping[str, str | bytes]) -> bytes:
    made = BytesIO()
    with ZipFile(made, "w") as archive:
        for name, data in files.items():
            archive.writestr(ZipInfo(name, ZIPPED_AT), data)
    return made.getvalue()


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
                "TRUNCATE object, deleted_note, import_run, imported_file, "
                "procrastinate_jobs CASCADE"
            )
        )
    engine.dispose()


@pytest.fixture
def me(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, MINE)


@pytest.fixture
def them(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, THEIRS)


def work(settings: Settings) -> None:
    asyncio.run(asyncio.wait_for(run_worker(settings, wait=False, tasks=()), 60))


def upload(client: TestClient, data: bytes, *, cloud: bool = False) -> int:
    reply = client.post(
        "/import/folder",
        params={"file_name": "my-notes.zip", "cloud_allowed": cloud},
        content=data,
    )
    return reply.status_code


def report(client: TestClient) -> ImportReport:
    return ImportReport.model_validate(client.get("/import/folder").json())


def imported(
    client: TestClient,
    settings: Settings,
    files: Mapping[str, str | bytes],
    *,
    cloud: bool = False,
) -> ImportReport:
    assert upload(client, zipped(files), cloud=cloud) == 202
    work(settings)
    return report(client)


def notes(client: TestClient) -> dict[str, dict[str, JsonValue]]:
    """The listed notes by name."""
    listed = client.get("/notes", params={"limit": 100}).json()["notes"]
    return {note["name"]: note for note in listed}


def rows(settings: Settings, query: str) -> list[tuple[object, ...]]:
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.connect() as connection:
        found = [tuple(row) for row in connection.execute(text(query))]
    engine.dispose()
    return found


FOLDER = {
    "vault/Minister.md": "He keeps bees.",
    "vault/ideas/River.md": "# The hidden river\n\nIt runs under the street.",
    "vault/2024-03-04.md": "A quiet day.",
    "vault/picture.png": b"not read",
    "vault/.trash/Old.md": "Thrown away.",
}


def test_port_3_the_same_folder_twice_adds_nothing(
    me: TestClient, settings: Settings
) -> None:
    first = imported(me, settings, FOLDER)

    assert (first.state, first.total, first.done) == ("done", 3, 3)
    assert (first.notes_added, first.journal_pages_added) == (2, 1)
    before = rows(settings, "SELECT id FROM object_version ORDER BY id")

    again = imported(me, settings, FOLDER)

    assert (again.notes_added, again.journal_pages_added) == (0, 0)
    assert again.already_here == 3
    assert again.not_imported == ()
    assert rows(settings, "SELECT id FROM object_version ORDER BY id") == before
    assert not list(settings.files_dir.rglob("*.zip"))


def test_a_folder_zipped_under_another_name_adds_nothing(
    me: TestClient, settings: Settings
) -> None:
    imported(me, settings, FOLDER)
    renamed = {name.replace("vault/", "copy/"): data for name, data in FOLDER.items()}

    again = imported(me, settings, renamed)

    assert again.already_here == 3
    assert len(rows(settings, "SELECT id FROM object")) == 3


def test_port_4_a_damaged_file_is_named_and_the_rest_come_in(
    me: TestClient, settings: Settings
) -> None:
    done = imported(
        me,
        settings,
        {"good.md": "Fine.", "harbour.md": b"\xff\xfe\x00broken", "too.md": "Also."},
    )

    assert done.state == "done"
    assert done.notes_added == 2
    assert [(p.path, p.reason) for p in done.not_imported] == [
        ("harbour.md", ProblemReason.DAMAGED)
    ]


def test_a_file_too_big_to_read_is_named(
    me: TestClient, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(folder_zip, "MAX_FILE_BYTES", 10)

    done = imported(me, settings, {"small.md": "Hi.", "big.md": "x" * 11})

    assert done.notes_added == 1
    assert [p.reason for p in done.not_imported] == [ProblemReason.TOO_BIG]


def test_a_changed_file_is_reported_and_your_note_stays(
    me: TestClient, settings: Settings
) -> None:
    imported(me, settings, {"Minister.md": "He keeps bees."})
    before = rows(settings, "SELECT content::text FROM object_version")

    again = imported(me, settings, {"Minister.md": "He keeps wasps."})

    (problem,) = again.not_imported
    assert (problem.path, problem.reason) == ("Minister.md", ProblemReason.CHANGED)
    assert str(problem.note_id) == notes(me)["Minister"]["id"]
    assert rows(settings, "SELECT content::text FROM object_version") == before


def test_a_deleted_note_stays_deleted(me: TestClient, settings: Settings) -> None:
    imported(me, settings, {"Minister.md": "He keeps bees."})
    note_id = notes(me)["Minister"]["id"]
    assert me.delete(f"/notes/{note_id}").is_success

    again = imported(me, settings, {"Minister.md": "He keeps bees."})

    assert again.already_here == 1
    assert notes(me) == {}


def test_notes_keep_their_dates_and_dated_files_are_journal_pages(
    me: TestClient, settings: Settings
) -> None:
    fields = "---\ncreated: 2020-01-02T10:00:00Z\nedited: 2021-02-03T11:00:00Z\n---\n"
    imported(
        me,
        settings,
        {"Old.md": fields + "# Old\n", "journal/2024-03-04.md": "A quiet day."},
    )

    dates = rows(
        settings,
        "SELECT extract(year FROM o.created_at), extract(year FROM v.created_at) "
        "FROM object o JOIN object_version v ON v.object_id = o.id ORDER BY 1",
    )
    assert dates == [(2020, 2021), (2023, 2023)]
    page = me.put("/daily-pages/2024-03-04").json()
    assert page["note"]["paragraphs"][0]["text"] == "A quiet day."


def test_the_file_name_becomes_the_heading_of_a_note_without_one(
    me: TestClient, settings: Settings
) -> None:
    imported(me, settings, FOLDER)

    assert {"Minister", "The hidden river"} <= set(notes(me))


def privacy(settings: Settings) -> dict[str, str]:
    """The chosen setting of each note, by its last line."""
    found = rows(
        settings,
        "SELECT p.text, coalesce(n.setting, 'default') FROM object o "
        "JOIN passage p ON p.object_id = o.id "
        "LEFT JOIN note_privacy n ON n.note_id = o.id ORDER BY p.position",
    )
    return {str(words): str(setting) for words, setting in found}


@pytest.mark.parametrize(
    ("cloud", "ordinary"), [(False, "local_only"), (True, "default")]
)
def test_the_box_decides_but_never_opens_journal_or_inbox_text(
    me: TestClient, settings: Settings, cloud: bool, ordinary: str
) -> None:
    files = {
        "River.md": "idea",
        "journal/Thoughts.md": "undated",
        "inbox/Captured.md": "captured",
    }

    imported(me, settings, files, cloud=cloud)

    found = privacy(settings)
    assert found["idea"] == ordinary
    assert found["undated"] == found["captured"] == "local_only"


def test_an_empty_journal_page_is_filled_and_kept_at_home(
    me: TestClient, settings: Settings
) -> None:
    page = me.put("/daily-pages/2024-03-04").json()["note"]["version"]["note_id"]
    chosen = me.put(f"/notes/{page}/privacy", json={"setting": "cloud_allowed"})
    assert chosen.is_success

    done = imported(me, settings, {"2024-03-04.md": "A quiet day."})

    assert done.journal_pages_added == 1
    assert privacy(settings)["A quiet day."] == "local_only"


def test_a_journal_page_you_wrote_is_left_as_it_is(
    me: TestClient, settings: Settings
) -> None:
    page = me.put("/daily-pages/2024-03-04").json()["note"]["version"]
    mine = {"type": "doc", "content": [paragraph("My own words.")]}
    saved = me.post(
        f"/notes/{page['note_id']}/versions",
        json={"version_id": str(uuid4()), "based_on_id": page["id"], "content": mine},
    )
    assert saved.is_success

    done = imported(me, settings, {"2024-03-04.md": "Other words."})

    (problem,) = done.not_imported
    assert problem.reason == ProblemReason.DAY_HAS_PAGE
    assert str(problem.day) == "2024-03-04"
    assert UUID(page["note_id"]) == problem.note_id
    assert "Other words." not in privacy(settings)


def test_an_import_run_again_after_a_stop_counts_the_same(
    me: TestClient, settings: Settings
) -> None:
    assert upload(me, zipped(FOLDER)) == 202
    kept = {path: path.read_bytes() for path in settings.files_dir.rglob("*.zip")}
    work(settings)
    first = report(me)
    # As if the worker had stopped after the notes were in, before it finished.
    for path, data in kept.items():
        path.write_bytes(data)
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.begin() as connection:
        connection.execute(text("UPDATE import_run SET state = 'running'"))
    engine.dispose()

    work(settings)

    assert report(me) == first
    assert len(rows(settings, "SELECT id FROM object")) == 3


def test_one_import_at_a_time_and_each_account_sees_its_own(
    me: TestClient, them: TestClient, settings: Settings
) -> None:
    mine = new_note(me, paragraph("Mine."))
    assert upload(me, zipped(FOLDER)) == 202
    assert upload(me, zipped(FOLDER)) == 409
    assert them.get("/import/folder").json() is None
    work(settings)

    theirs = imported(them, settings, FOLDER)

    assert (theirs.notes_added, theirs.journal_pages_added) == (2, 1)
    assert theirs.already_here == 0
    assert mine not in {str(note["id"]) for note in notes(them).values()}
    assert report(me).notes_added == 2


def test_a_file_with_the_id_of_another_accounts_note_becomes_your_own(
    me: TestClient, them: TestClient, settings: Settings
) -> None:
    mine = new_note(me, paragraph("Mine."))

    done = imported(them, settings, {"copy.md": f"---\nid: {mine}\n---\nTheirs.\n"})

    assert done.notes_added == 1
    assert me.get(f"/notes/{mine}").json()["paragraphs"][0]["text"] == "Mine."


@pytest.mark.parametrize(
    ("data", "status"),
    [(b"not a zip", 415), (zipped({"a.txt": "no"}), 422)],
)
def test_a_zip_that_cannot_be_used_is_refused_and_not_kept(
    me: TestClient, settings: Settings, data: bytes, status: int
) -> None:
    assert upload(me, data) == status
    assert me.get("/import/folder").json() is None
    assert not list(settings.files_dir.rglob("*.zip"))


@pytest.mark.parametrize("limit", ["MAX_ENTRIES", "MAX_UNPACKED_BYTES"])
def test_a_zip_that_holds_too_much_is_refused(
    me: TestClient, monkeypatch: pytest.MonkeyPatch, limit: str
) -> None:
    monkeypatch.setattr(folder_zip, limit, 1)

    assert upload(me, zipped(FOLDER)) == 413
