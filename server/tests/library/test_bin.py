"""The bin: a deleted note can be put back as it was."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from tests.library.writing import new_note
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

PNG = b"\x89PNG\r\n\x1a\n" + b"a picture"


@pytest.fixture(scope="module")
def settings() -> Iterator[Settings]:
    with two_signed_in_accounts() as made:
        yield made


@pytest.fixture
def me(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, MINE)


@pytest.fixture
def them(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, THEIRS)


def binned(client: TestClient) -> list[str]:
    return [note["id"] for note in client.get("/bin").json()["notes"]]


def filed_note(me: TestClient) -> tuple[str, str, str, str, str]:
    """A note with a picture, a tag, a space, and a link each way."""
    image = str(uuid4())
    note = new_note(me, {"type": "noteImage", "attrs": {"imageId": image, "alt": "x"}})
    other = new_note(me)
    assert me.put(f"/notes/{note}/images/{image}", content=PNG).is_success
    tag, space = str(uuid4()), str(uuid4())
    me.post("/tags", json={"id": tag, "name": f"River {tag}"})
    me.put(f"/tags/{tag}/notes/{note}")
    me.post("/spaces", json={"id": space, "name": "Shelf", "template": "blank"})
    me.put(f"/spaces/{space}/notes/{note}")
    for source, target in ((note, other), (other, note)):
        link = {"link_id": str(uuid4()), "from_note_id": source, "to_note_id": target}
        assert me.post("/links", json=link).is_success
    return note, other, image, tag, space


def test_a_binned_note_is_gone_and_comes_back_whole(
    me: TestClient, them: TestClient
) -> None:
    note, other, image, tag, space = filed_note(me)
    before = me.get(f"/notes/{note}").json()

    assert them.post(f"/notes/{note}/bin").status_code == 404
    assert me.post(f"/notes/{note}/bin").status_code == 204
    assert me.post(f"/notes/{note}/bin").status_code == 204

    assert me.get(f"/notes/{note}").status_code == 404
    assert me.get(f"/images/{image}").status_code == 404
    assert me.get(f"/notes/{other}/links").json() == []
    assert binned(me) == [note]
    assert binned(them) == []
    assert them.post(f"/bin/{note}/restore").status_code == 404
    them.delete(f"/bin/{note}")

    assert me.post(f"/bin/{note}/restore").json() == {"day_taken": False}

    assert binned(me) == []
    assert me.get(f"/notes/{note}").json() == before
    assert me.get(f"/images/{image}").content == PNG
    assert [found["id"] for found in me.get(f"/notes/{note}/tags").json()] == [tag]
    members = me.get(f"/spaces/{space}/notes").text
    assert note in members
    assert len(me.get(f"/notes/{note}/links").json()) == 1
    assert len(me.get(f"/notes/{other}/links").json()) == 1


@pytest.mark.parametrize("path", ["/bin/{note}", "/notes/{note}"])
def test_a_note_in_the_bin_can_be_deleted_for_good(me: TestClient, path: str) -> None:
    note = new_note(me)
    assert me.post(f"/notes/{note}/bin").status_code == 204

    assert me.delete(path.format(note=note)).status_code == 204

    assert note not in binned(me)
    assert me.post(f"/bin/{note}/restore").status_code == 404


def test_a_journal_page_whose_day_is_taken_comes_back_private(me: TestClient) -> None:
    def page() -> str:
        return me.put("/daily-pages/2027-01-05").json()["note"]["version"]["note_id"]

    first = page()
    assert me.post(f"/notes/{first}/bin").status_code == 204
    assert me.get("/bin").json()["notes"][0]["name"] == "Journal, 5 January 2027"
    page()

    assert me.post(f"/bin/{first}/restore").json() == {"day_taken": True}
    assert me.get(f"/notes/{first}/privacy").json()["setting"] == "local_only"


def test_a_note_binned_for_a_month_is_gone(me: TestClient, settings: Settings) -> None:
    note = new_note(me)
    assert me.post(f"/notes/{note}/bin").status_code == 204
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.begin() as connection:
        connection.execute(
            text("UPDATE binned_note SET deleted_at = now() - interval '31 days'")
        )
    engine.dispose()

    assert note not in binned(me)
    assert me.post(f"/bin/{note}/restore").status_code == 404
