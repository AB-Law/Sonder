"""Linking notes, through the web API on a real database."""

from collections.abc import Iterator
from datetime import datetime
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.graph.service import Backlink
from sonder.settings import Settings
from tests.notes.builders import document
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    with two_signed_in_accounts() as settings:
        yield settings


@pytest.fixture
def client(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, MINE)


@pytest.fixture
def stranger(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, THEIRS)


class Written:
    """A note of one paragraph, already stored."""

    def __init__(self, client: TestClient, words: str) -> None:
        self.id, self.version_id, self.paragraph = uuid4(), uuid4(), uuid4()
        sent = {
            "note_id": str(self.id),
            "version_id": str(self.version_id),
            "content": document((self.paragraph, words)),
        }
        assert client.post("/notes", json=sent).status_code == 201

    def rewrite(self, client: TestClient, paragraph: UUID, words: str) -> None:
        edit = {
            "version_id": str(uuid4()),
            "based_on_id": str(self.version_id),
            "content": document((paragraph, words)),
        }
        assert client.post(f"/notes/{self.id}/versions", json=edit).status_code == 200


def link(source: Written, target: Written, **more: str) -> dict[str, str]:
    return {
        "link_id": str(uuid4()),
        "from_note_id": str(source.id),
        "to_note_id": str(target.id),
        **more,
    }


def delete_for_good(settings: Settings, note: Written) -> None:
    """Stands in for deleting a note, which the app cannot do yet."""
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.begin() as connection:
        for statement in (
            "DELETE FROM passage WHERE object_id = :id",
            "DELETE FROM object_version WHERE object_id = :id",
            "DELETE FROM object WHERE id = :id",
        ):
            connection.execute(text(statement), {"id": note.id})
    engine.dispose()


def test_link_1_the_target_lists_the_source_as_a_backlink(client: TestClient) -> None:
    a, b = Written(client, "Ambition and its cost"), Written(client, "Power")
    sent = link(a, b, passage_id=str(a.paragraph))

    made = client.post("/links", json=sent)
    [backlink] = client.get(f"/notes/{b.id}/backlinks").json()

    assert made.status_code == 201
    assert backlink["link"] == made.json()
    assert (made.json()["kind"], made.json()["origin"]) == ("relates_to", "you")
    assert made.json()["review_state"] == "accepted"
    assert backlink["source_name"] == "Ambition and its cost"
    assert backlink["passage_text"] == "Ambition and its cost"
    assert client.get(f"/notes/{a.id}/backlinks").json() == []


def test_a_backlink_says_if_it_is_a_journal_page_and_when_it_was_edited(
    client: TestClient,
) -> None:
    target, plain = Written(client, "Rivers"), Written(client, "A walk")
    opened = client.put("/daily-pages/2026-03-01").json()
    page = str(opened["note"]["version"]["note_id"])
    client.post("/links", json=link(plain, target))
    client.post("/links", json=link(plain, target) | {"from_note_id": page})
    before = client.get(f"/notes/{target.id}/backlinks").json()

    plain.rewrite(client, plain.paragraph, "A longer walk")
    after = client.get(f"/notes/{target.id}/backlinks").json()

    journal = {b["link"]["from_note_id"]: b["source_is_journal"] for b in after}
    assert journal == {str(plain.id): False, page: True}
    assert _edited(after, plain) > _edited(before, plain)


def _edited(reply: object, source: Written) -> datetime:
    backlinks = TypeAdapter(list[Backlink]).validate_python(reply)
    [found] = [b for b in backlinks if b.link.from_note_id == source.id]
    return found.source_edited_at


def test_link_2_a_renamed_target_shows_its_new_name(client: TestClient) -> None:
    a, b = Written(client, "A"), Written(client, "Old name")
    client.post("/links", json=link(a, b))

    b.rewrite(client, b.paragraph, "New name")
    [out] = client.get(f"/notes/{a.id}/links").json()

    assert (out["link"]["to_note_id"], out["target_name"]) == (str(b.id), "New name")


def test_link_3_a_deleted_target_shows_as_removed(
    client: TestClient, two_accounts: Settings
) -> None:
    a, b = Written(client, "See the other note"), Written(client, "Doomed")
    client.post("/links", json=link(a, b))

    delete_for_good(two_accounts, b)
    [out] = client.get(f"/notes/{a.id}/links").json()
    kept = client.get(f"/notes/{a.id}").json()

    assert (out["link"]["to_note_id"], out["target_name"]) == (str(b.id), None)
    assert kept["paragraphs"][0]["text"] == "See the other note"


def test_a_backlink_outlives_the_paragraph_that_held_it(client: TestClient) -> None:
    a, b = Written(client, "Mentions B"), Written(client, "B")
    client.post("/links", json=link(a, b, passage_id=str(a.paragraph)))

    a.rewrite(client, uuid4(), "Something else")
    [backlink] = client.get(f"/notes/{b.id}/backlinks").json()

    assert backlink["passage_text"] is None
    assert backlink["source_name"] == "Something else"


def test_a_link_is_named_renamed_and_removed(client: TestClient) -> None:
    a, b = Written(client, "Rain"), Written(client, "Floods")
    sent = link(a, b, kind="causes")
    path = f"/links/{sent['link_id']}"
    client.post("/links", json=sent)

    renamed = client.patch(path, json={"kind": "part_of"})
    resent = client.post("/links", json=sent)
    removed = client.delete(path)

    assert renamed.json()["kind"] == "part_of"
    assert resent.json() == renamed.json()
    assert (removed.status_code, client.delete(path).status_code) == (204, 404)
    assert client.get(f"/notes/{a.id}/links").json() == []
    assert client.get(f"/notes/{b.id}").status_code == 200


def test_a_link_needs_two_notes_and_a_paragraph_that_exist(
    client: TestClient,
) -> None:
    a, b = Written(client, "secret a"), Written(client, "secret b")
    sent = link(a, b)
    client.post("/links", json=sent)

    replies = [
        client.post("/links", json=link(a, b) | {"to_note_id": str(uuid4())}),
        client.post("/links", json=link(a, b, passage_id=str(b.paragraph))),
        client.post("/links", json=sent | {"to_note_id": str(a.id)}),
        client.post("/links", json=link(a, b, kind="secret kind")),
        client.get(f"/notes/{uuid4()}/backlinks"),
    ]

    assert [reply.status_code for reply in replies] == [404, 422, 409, 422, 404]
    assert all("secret" not in reply.text for reply in replies)


def test_another_account_cannot_link_to_see_or_change_links(
    client: TestClient, stranger: TestClient
) -> None:
    a, b = Written(client, "private a"), Written(client, "private b")
    theirs = Written(stranger, "their note")
    sent = link(a, b)
    client.post("/links", json=sent)
    path = f"/links/{sent['link_id']}"

    replies = [
        stranger.post("/links", json=link(theirs, a)),
        stranger.post("/links", json=link(a, theirs)),
        stranger.post("/links", json=sent),
        stranger.post(
            "/links", json=link(theirs, theirs) | {"link_id": sent["link_id"]}
        ),
        stranger.get(f"/notes/{a.id}/links"),
        stranger.get(f"/notes/{b.id}/backlinks"),
        stranger.patch(path, json={"kind": "causes"}),
        stranger.delete(path),
    ]

    codes = [reply.status_code for reply in replies]
    assert codes == [404, 404, 404, 409, 404, 404, 404, 404]
    assert all("private" not in reply.text for reply in replies)
    [out] = client.get(f"/notes/{a.id}/links").json()
    assert out["link"]["kind"] == "relates_to"
