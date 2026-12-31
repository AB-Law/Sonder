"""Hosted mode: several accounts on one server, each with only its own things."""

import io
from collections.abc import Iterator
from uuid import uuid4
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sonder.api.app import create_app
from sonder.cli import invite
from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from tests.conftest import empty_database, migrate
from tests.library.test_images import PNG
from tests.notes.builders import document

pytestmark = pytest.mark.integration

PASSWORD = "correct horse battery"


@pytest.fixture
def hosted() -> Iterator[Settings]:
    with empty_database() as settings:
        migrate(settings)
        yield settings.model_copy(update={"hosted": True})


def person(name: str) -> dict[str, str]:
    return {"name": name, "email": f"{name}@example.com", "password": PASSWORD}


def invitation(settings: Settings, capsys: pytest.CaptureFixture[str]) -> str:
    """Made as the owner makes one, by the command."""
    assert invite.run(settings) == 0
    first = capsys.readouterr().out.splitlines()[0]
    return first.removeprefix("Invitation code: ")


def join(client: TestClient, name: str, code: str, expect: int = 201) -> None:
    sent = {**person(name), "invitation": code}
    assert client.post("/auth/register", json=sent).status_code == expect


def write_note(client: TestClient, words: str) -> tuple[str, str]:
    """The new note's ID and its version's."""
    note_id, version_id = str(uuid4()), str(uuid4())
    sent = {
        "note_id": note_id,
        "version_id": version_id,
        "content": document((uuid4(), words)),
    }
    assert client.post("/notes", json=sent).status_code == 201
    return note_id, version_id


def exported_text(client: TestClient) -> str:
    reply = client.get("/export/json")
    assert reply.status_code == 200
    with ZipFile(io.BytesIO(reply.content)) as archive:
        return "".join(
            archive.read(name).decode("latin-1") for name in archive.namelist()
        )


def test_host_2_two_accounts_cannot_reach_each_others_things(
    hosted: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    app = create_app(hosted)
    with TestClient(app) as first, TestClient(app) as second:
        join(first, "asha", invitation(hosted, capsys))
        join(second, "bala", invitation(hosted, capsys))
        note_id, version_id = write_note(first, "asha's own words")
        image_id = str(uuid4())
        added = first.put(f"/notes/{note_id}/images/{image_id}", content=PNG)
        assert added.status_code == 204
        write_note(second, "bala's own words")

        assert second.get(f"/notes/{note_id}").status_code == 404
        change = {
            "version_id": str(uuid4()),
            "based_on_id": version_id,
            "content": document((uuid4(), "taken over")),
        }
        saved = second.post(f"/notes/{note_id}/versions", json=change)
        assert saved.status_code == 404
        assert second.get(f"/images/{image_id}").status_code == 404

        assert "asha's own words" not in exported_text(second)
        assert "bala's own words" not in exported_text(first)
        assert "asha's own words" in exported_text(first)
        assert first.get("/auth/me").json()["email"] == "asha@example.com"
        assert second.get("/auth/me").json()["email"] == "bala@example.com"


def test_host_2_each_email_has_one_account_and_signs_in_to_it(
    hosted: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    with TestClient(create_app(hosted)) as client:
        join(client, "asha", invitation(hosted, capsys))
        join(client, "bala", invitation(hosted, capsys))
        unused = invitation(hosted, capsys)
        sent = {**person("asha"), "invitation": unused}
        again = client.post("/auth/register", json=sent)
        assert again.status_code == 409
        assert "set-cookie" not in again.headers

        client.cookies.clear()
        credentials = {"email": "bala@example.com", "password": PASSWORD}
        signed_in = client.post("/auth/sign-in", json=credentials)

        assert signed_in.json()["name"] == "bala"
        assert client.get("/auth/me").json()["name"] == "bala"
        # The refused sign-up did not use the invitation up.
        join(client, "chand", unused)


def test_host_3_outside_hosted_mode_a_second_account_is_refused(
    hosted: Settings,
) -> None:
    alone = hosted.model_copy(update={"hosted": False})
    with TestClient(create_app(alone)) as client:
        assert client.post("/auth/register", json=person("asha")).status_code == 201
        client.cookies.clear()

        second = client.post("/auth/register", json=person("bala"))

        assert second.status_code == 409
    engine = create_engine(sqlalchemy_url(hosted.database_url))
    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM account")).scalar() == 1
    engine.dispose()
