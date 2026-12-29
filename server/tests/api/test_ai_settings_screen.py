"""What the AI settings screen reads and changes, with two accounts."""

import asyncio
from collections.abc import Iterator
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from sonder.database.service import Database
from sonder.settings import Settings
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

KEY = "sk-pretend-0123456789-abcdWXYZ"


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    with two_signed_in_accounts() as settings:
        secret_file = settings.files_dir / "secret" / "ai-keys.key"
        # Nothing listens here, so the local model is off on every computer.
        yield Settings.model_validate(
            settings.model_dump()
            | {"secret_file": secret_file, "ollama_url": "http://127.0.0.1:1"}
        )


@pytest.fixture
def client(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, MINE)


@pytest.fixture
def stranger(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, THEIRS)


def test_the_local_model_is_off_and_can_be_chosen(
    client: TestClient, stranger: TestClient
) -> None:
    before = client.get("/ai/local").json()
    chosen = client.put("/ai/local", json={"model": "gpt-oss:20b"}).json()

    assert (before["model"], before["state"]) == ("gemma4:12b", "off")
    assert chosen["model"] == "gpt-oss:20b"
    assert stranger.get("/ai/local").json()["model"] == "gemma4:12b"
    refused = client.put("/ai/local", json={"model": "gpt-oss:120b-cloud"})
    assert refused.status_code == 422


def test_the_first_key_picks_the_company_after_other_settings(
    client: TestClient,
) -> None:
    client.put("/ai/local", json={"model": "gemma4:12b"})

    client.put("/ai/keys/openai", json={"key": KEY})

    settings = client.get("/ai/settings").json()
    assert settings["company"] == "openai"
    assert {"company": "openai", "model": "gpt-6-luna"} in settings["models"]
    client.delete("/ai/keys/openai")


def test_the_cap_is_yours_and_zero_pauses(
    client: TestClient, stranger: TestClient
) -> None:
    changed = client.put("/ai/spending/cap", json={"cap_microdollars": 0}).json()

    assert (changed["cap_microdollars"], changed["paused"]) == (0, True)
    assert stranger.get("/ai/spending").json()["cap_microdollars"] == 5_000_000
    for bad in (-1, 1_000_000_001):
        reply = client.put("/ai/spending/cap", json={"cap_microdollars": bad})
        assert reply.status_code == 422


def _new_note(client: TestClient, words: str) -> UUID:
    note_id = uuid4()
    paragraph = {
        "type": "paragraph",
        "attrs": {"id": str(uuid4())},
        "content": [{"type": "text", "text": words}],
    }
    body = {
        "note_id": str(note_id),
        "version_id": str(uuid4()),
        "content": {"type": "doc", "content": [paragraph]},
    }
    assert client.post("/notes", json=body).is_success
    return note_id


def _fail_a_job(settings: Settings, note_id: UUID) -> None:
    async def insert() -> None:
        database = Database(settings.database_url)
        async with database.transaction() as session:
            await session.execute(
                text(
                    "INSERT INTO ai_job (note_id, task, owner_id, version_id, status,"
                    " ticket, attempts, failure) SELECT id, 'find_things', owner_id,"
                    " gen_random_uuid(), 'failed', 1, 5, 'ModelFailedError'"
                    " FROM object WHERE id = :note"
                ),
                {"note": note_id},
            )
        await database.close()

    asyncio.run(insert())


def test_a_failed_job_is_listed_and_retried_only_by_its_owner(
    two_accounts: Settings, client: TestClient, stranger: TestClient
) -> None:
    note_id = _new_note(client, "The lighthouse keeper")
    _fail_a_job(two_accounts, note_id)
    job = {"note_id": str(note_id), "task": "find_things"}

    assert stranger.get("/ai/jobs").json() == []
    assert stranger.post("/ai/jobs/retry", json=job).status_code == 404
    [failed] = client.get("/ai/jobs").json()
    assert (failed["note_name"], failed["status"]) == (
        "The lighthouse keeper",
        "failed",
    )
    assert client.post("/ai/jobs/retry", json=job).status_code == 204
    [waiting] = client.get("/ai/jobs").json()
    assert (waiting["status"], waiting["attempts"]) == ("waiting", 0)
    assert client.post("/ai/jobs/retry", json=job).status_code == 404
