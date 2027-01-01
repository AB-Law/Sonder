"""HOST-16: one account cannot fill a hosted server with small things, or hog it."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi import HTTPException, Request
from fastapi.testclient import TestClient

from sonder.accounts.service import AccountId
from sonder.api.app import create_app
from sonder.api.rate_limit import EVERYTHING, HEAVY, RateLimit
from sonder.settings import Settings
from tests.api.test_hosted import invitation, join, write_note
from tests.conftest import empty_database, migrate
from tests.library.test_images import PNG

MEGABYTE = 1024 * 1024
OWNER = AccountId(1)


def asked(path: str, method: str = "GET") -> Request:
    headers: list[tuple[bytes, bytes]] = []
    scope: dict[str, object] = {"type": "http", "method": method, "path": path}
    return Request({**scope, "headers": headers, "query_string": b""})


def test_calls_past_the_limit_are_refused_until_time_passes() -> None:
    now = [0.0]
    limit = RateLimit(lambda: now[0])
    for _ in range(EVERYTHING.most):
        limit(asked("/notes"), OWNER)

    one_more = asked("/notes")
    with pytest.raises(HTTPException) as refused:
        limit(one_more, OWNER)

    assert refused.value.status_code == 429
    assert refused.value.headers == {"Retry-After": "60"}
    limit(asked("/notes"), AccountId(2))
    now[0] = 60
    limit(asked("/notes"), OWNER)


def test_exports_have_a_lower_limit_of_their_own() -> None:
    limit = RateLimit(lambda: 0.0)
    for _ in range(HEAVY["/export/"].most):
        limit(asked("/export/json"), OWNER)

    one_more = asked("/export/markdown")
    with pytest.raises(HTTPException):
        limit(one_more, OWNER)

    limit(asked("/notes"), OWNER)


def test_asking_how_an_import_is_going_is_not_an_import() -> None:
    limit = RateLimit(lambda: 0.0)

    for _ in range(HEAVY["/import/"].most + 1):
        limit(asked("/import/folder"), OWNER)


@pytest.fixture
def full(
    tmp_path_factory: pytest.TempPathFactory, capsys: pytest.CaptureFixture[str]
) -> Iterator[TestClient]:
    """A hosted account that a picture has filled to the last few bytes."""
    with empty_database() as settings:
        migrate(settings)
        files = tmp_path_factory.mktemp("files")
        changed = {"hosted": True, "storage_limit_mb": 1, "files_dir": files}
        hosted: Settings = settings.model_copy(update=changed)
        with TestClient(create_app(hosted)) as client:
            join(client, "asha", invitation(hosted, capsys))
            note_id, _ = write_note(client, "words")
            picture = PNG + bytes(MEGABYTE - 1500)
            path = f"/notes/{note_id}/images/{uuid4()}"
            assert client.put(path, content=picture).status_code == 204
            yield client


def add_tags(client: TestClient, most: int) -> list[int]:
    return [
        client.post("/tags", json={"id": str(uuid4()), "name": f"t{n}"}).status_code
        for n in range(most)
    ]


@pytest.mark.integration
def test_small_things_count_towards_the_room(full: TestClient) -> None:
    replies = add_tags(full, 40)

    assert replies[0] == 201
    assert replies[-1] == 507
    space = {"id": str(uuid4()), "name": "More", "template": "blank"}
    assert full.post("/spaces", json=space).status_code == 507


@pytest.mark.integration
def test_a_full_account_can_still_search_and_keep_a_note_private(
    full: TestClient,
) -> None:
    add_tags(full, 40)
    note_id = full.post("/notes/find-by-name", json={}).json()["notes"][0]["id"]

    assert full.post("/search", json={"words": "words"}).status_code == 200
    closed = {"setting": "no_ai"}
    assert full.put(f"/notes/{note_id}/privacy", json=closed).status_code < 300
