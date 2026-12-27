"""Creating, saving and reading notes through the web API."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sonder.accounts.tokens import token_hash
from sonder.api.app import create_app
from sonder.api.session import COOKIE_NAME
from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from tests.conftest import empty_database, migrate
from tests.notes.builders import document

pytestmark = pytest.mark.integration

# Sign-in tokens, one for each account.
MINE = "my browser"
THEIRS = "their browser"


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    """A copy allows one account, so this database has that limit taken off.

    Sign-in only knows the first account, so both sessions are stored directly.
    """
    with empty_database() as settings:
        migrate(settings)
        engine = create_engine(sqlalchemy_url(settings.database_url))
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE account DROP CONSTRAINT ck_account_only_one")
            )
            for account_id, token in enumerate((MINE, THEIRS), start=1):
                connection.execute(
                    text(
                        "INSERT INTO account (id, name, email, password_hash) "
                        "VALUES (:id, 'Test', :email, 'not a hash')"
                    ),
                    {"id": account_id, "email": f"{account_id}@example.com"},
                )
                connection.execute(
                    text(
                        "INSERT INTO sign_in (token_hash, account_id, expires_at) "
                        "VALUES (:hash, :id, now() + interval '1 hour')"
                    ),
                    {"id": account_id, "hash": token_hash(token)},
                )
        engine.dispose()
        yield settings


def signed_in(settings: Settings, token: str) -> Iterator[TestClient]:
    with TestClient(create_app(settings), cookies={COOKIE_NAME: token}) as client:
        yield client


@pytest.fixture
def client(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, MINE)


@pytest.fixture
def stranger(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, THEIRS)


def new_note(words: str) -> dict[str, object]:
    return {
        "note_id": str(uuid4()),
        "version_id": str(uuid4()),
        "content": document((uuid4(), words)),
    }


def edit(based_on_id: object, words: str) -> dict[str, object]:
    return {
        "version_id": str(uuid4()),
        "based_on_id": based_on_id,
        "content": document((uuid4(), words)),
    }


def test_a_note_is_created_saved_and_read(client: TestClient) -> None:
    sent = new_note("first")
    path = f"/notes/{sent['note_id']}"

    created = client.post("/notes", json=sent)
    saved = client.post(f"{path}/versions", json=edit(sent["version_id"], "second"))
    note = client.get(path).json()
    first = client.get(f"{path}/versions/{sent['version_id']}").json()

    assert (created.status_code, saved.status_code) == (201, 200)
    assert saved.json()["unseen"] is None
    assert note["paragraphs"][0]["text"] == "second"
    assert note["version"] == saved.json()["version"]
    assert first["content"] == sent["content"]


def test_save_3_the_same_change_sent_twice_is_stored_once(client: TestClient) -> None:
    sent = new_note("first")
    path = f"/notes/{sent['note_id']}/versions"
    change = edit(sent["version_id"], "second")

    created = client.post("/notes", json=sent)
    again = client.post("/notes", json=sent)
    saved = client.post(path, json=change)
    resent = client.post(path, json=change)

    assert created.json() == again.json()
    assert saved.json() == resent.json()
    assert resent.json()["version"]["number"] == 2


def test_saving_from_a_stale_version_returns_both_texts(client: TestClient) -> None:
    sent = new_note("first")
    path = f"/notes/{sent['note_id']}/versions"
    client.post("/notes", json=sent)
    client.post(path, json=edit(sent["version_id"], "from the laptop"))

    stale = client.post(path, json=edit(sent["version_id"], "from the phone"))

    assert stale.status_code == 200
    body = stale.json()
    assert body["version"]["content"]["content"][0]["content"][0]["text"] == (
        "from the phone"
    )
    assert body["unseen"]["content"]["content"][0]["content"][0]["text"] == (
        "from the laptop"
    )


def test_another_account_cannot_read_or_change_a_note(
    client: TestClient, stranger: TestClient
) -> None:
    sent = new_note("private")
    path = f"/notes/{sent['note_id']}"
    client.post("/notes", json=sent)

    replies = [
        stranger.get(path),
        stranger.get(f"{path}/versions/{sent['version_id']}"),
        stranger.post(f"{path}/versions", json=edit(sent["version_id"], "theirs")),
        stranger.post("/notes", json=sent),
    ]

    assert [reply.status_code for reply in replies] == [404, 404, 404, 409]
    assert all("private" not in reply.text for reply in replies)
    assert client.get(path).json()["paragraphs"][0]["text"] == "private"


def test_refused_requests_say_why_without_repeating_the_writing(
    client: TestClient,
) -> None:
    sent = new_note("secret words")
    path = f"/notes/{sent['note_id']}"
    client.post("/notes", json=sent)

    missing = client.get(f"/notes/{uuid4()}")
    reused = client.post("/notes", json=sent | {"content": document()})
    unknown = client.post(f"{path}/versions", json=edit(str(uuid4()), "secret words"))
    unreadable = client.post(
        "/notes", json=new_note("x") | {"content": {"secret words": 1}}
    )

    replies = [missing, reused, unknown, unreadable]
    assert [reply.status_code for reply in replies] == [404, 409, 409, 422]
    assert all("secret" not in reply.text for reply in replies)
