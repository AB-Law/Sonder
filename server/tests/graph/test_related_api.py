"""AI-20: a note's related notes through the web API, "Not related" and its undo."""

import asyncio
from collections.abc import Iterator
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import PostgresDsn

from sonder.accounts.service import AccountId
from sonder.database.service import Database, sqlalchemy_url
from sonder.graph.related_service import NewRelated, Quoted, RelatedNotes
from sonder.settings import Settings
from tests.graph.test_links import Written
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

# The account signed in as MINE.
MY_ACCOUNT = AccountId(1)
REASON = "Both are about covering something up."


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


def _relate(settings: Settings, here: Written, there: Written) -> None:
    """Stands in for AI having compared the two notes."""

    async def store() -> None:
        url = sqlalchemy_url(settings.database_url).set(drivername="postgresql")
        database = Database(PostgresDsn(url.render_as_string(hide_password=False)))
        new = NewRelated(
            to_note_id=there.id,
            reason=REASON,
            here=Quoted(passage_id=here.paragraph, quote="river"),
            there=Quoted(passage_id=there.paragraph, quote="road"),
        )
        async with database.transaction() as session:
            await RelatedNotes(database).store_in(
                session, MY_ACCOUNT, here.id, (new,), frozenset()
            )
        await database.close()

    asyncio.run(store())


def _pair(client: TestClient, settings: Settings) -> tuple[Written, Written]:
    here = Written(client, "The river was hidden.")
    there = Written(client, "The road covers it.")
    _relate(settings, here, there)
    return here, there


def _listed(client: TestClient, note: UUID) -> list[dict[str, object]]:
    answer = client.get(f"/notes/{note}/related")
    assert answer.status_code == 200
    return list(answer.json()["related"])


def _removed(there: Written, here: Written) -> dict[str, object]:
    return {
        "to_note_id": str(there.id),
        "reason": REASON,
        "here": {"passage_id": str(here.paragraph), "quote": "river"},
        "there": {"passage_id": str(there.paragraph), "quote": "road"},
    }


def test_related_notes_have_a_reason_and_both_quotes(
    client: TestClient, two_accounts: Settings
) -> None:
    here, there = _pair(client, two_accounts)

    (seen,) = _listed(client, here.id)
    assert seen["note_id"] == str(there.id)
    assert seen["name"] == "The road covers it."
    assert seen["reason"] == REASON
    assert seen["kind_name"] == ""
    (back,) = _listed(client, there.id)
    assert back["note_id"] == str(here.id)
    # They are listed as related, and not under "Linked here" as well.
    assert client.get(f"/notes/{there.id}/backlinks").json() == []
    # The map draws every link, so it asks for these too.
    asked = client.get(f"/notes/{there.id}/backlinks", params={"related": True})
    assert [each["link"]["from_note_id"] for each in asked.json()] == [str(here.id)]


def test_not_related_is_kept_until_it_is_undone(
    client: TestClient, two_accounts: Settings
) -> None:
    here, there = _pair(client, two_accounts)
    (seen,) = _listed(client, here.id)

    assert client.delete(f"/links/{seen['link_id']}").status_code == 204
    assert _listed(client, here.id) == []
    assert _listed(client, there.id) == []

    url = f"/notes/{here.id}/related"
    assert client.post(url, json=_removed(there, here)).status_code == 204
    (again,) = _listed(client, here.id)
    assert again["reason"] == REASON
    # Only something you said no to can be put back.
    assert client.post(url, json=_removed(there, here)).status_code == 404


def test_another_account_sees_and_changes_nothing(
    client: TestClient, stranger: TestClient, two_accounts: Settings
) -> None:
    here, there = _pair(client, two_accounts)
    (seen,) = _listed(client, here.id)

    assert stranger.get(f"/notes/{here.id}/related").status_code == 404
    assert stranger.delete(f"/links/{seen['link_id']}").status_code == 404
    client.delete(f"/links/{seen['link_id']}")
    url = f"/notes/{here.id}/related"
    assert stranger.post(url, json=_removed(there, here)).status_code == 404
    assert _listed(client, here.id) == []
