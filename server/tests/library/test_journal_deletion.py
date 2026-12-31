"""Deleting one journal page (HIST-2), through the app on a real database."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from tests.library.found_items import (
    add_connection,
    add_contradiction,
    add_found_items,
    add_view,
)
from tests.library.test_deletion import add_image, link, rows_naming, run_jobs, stored
from tests.notes.builders import document
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

DAY, DAY_BEFORE = "/daily-pages/2026-03-02", "/daily-pages/2026-03-01"
# What AI made, beyond the columns every deletion test looks in.
AI_COLUMNS = (
    ("mention", "note_id"),
    ("suggestion", "note_id"),
    ("suggestion", "target_note_id"),
    ("connection", "first_note_id"),
    ("connection", "second_note_id"),
    ("stated_view", "note_id"),
    ("contradiction", "note_id"),
    ("contradiction", "other_note_id"),
)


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


def write_page(client: TestClient, day: str, words: str) -> tuple[str, str]:
    """Writes on the day's page, and answers its note and paragraph."""
    opened = client.put(day).json()["note"]["version"]
    paragraph = uuid4()
    edit = {
        "version_id": str(uuid4()),
        "based_on_id": opened["id"],
        "content": document((paragraph, words)),
    }
    note_id = str(opened["note_id"])
    assert client.post(f"/notes/{note_id}/versions", json=edit).status_code == 200
    return note_id, str(paragraph)


def ai_rows_naming(settings: Settings, note_id: str) -> list[str]:
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.connect() as connection:
        found = [
            f"{table}.{column}"
            for table, column in AI_COLUMNS
            if connection.scalar(
                # The names come from the list above, never from input.
                text(f"SELECT count(*) FROM {table} WHERE {column} = :id"),  # noqa: S608
                {"id": note_id},
            )
        ]
    engine.dispose()
    return found


def test_nothing_of_a_deleted_journal_page_remains(
    me: TestClient, settings: Settings
) -> None:
    page, said = write_page(me, DAY, "Other note: a secret")
    kept, kept_said = write_page(me, DAY_BEFORE, "The note of the day before")
    other = stored(me, "Kept")
    link(me, page, other)
    link(me, other, page)
    image = add_image(me, page)
    add_found_items(settings, page, said)
    add_connection(settings, (page, said), (kept, kept_said))
    add_view(settings, page, said)
    add_contradiction(settings, (page, said), (kept, kept_said))
    assert rows_naming(settings, page)
    assert ai_rows_naming(settings, page)
    before = me.get(f"/notes/{kept}").json()

    assert me.delete(f"/notes/{page}").status_code == 204
    run_jobs(settings)

    assert rows_naming(settings, page) == []
    assert ai_rows_naming(settings, page) == []
    assert me.get(f"/images/{image}").status_code == 404
    assert me.get(f"/notes/{kept}").json() == before
    assert me.put(DAY_BEFORE).json()["note"]["version"]["note_id"] == kept

    again = me.put(DAY).json()["note"]
    assert again["version"]["note_id"] != page
    assert [paragraph["text"] for paragraph in again["paragraphs"]] == [""]


def test_another_account_cannot_delete_my_journal_page(
    me: TestClient, them: TestClient
) -> None:
    page, _ = write_page(me, "/daily-pages/2026-04-01", "Mine alone")

    assert them.delete(f"/notes/{page}").status_code == 404
    assert me.get(f"/notes/{page}").status_code == 200
