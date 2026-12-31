"""HOST-7: deleting an account leaves no row or file of it."""

import asyncio
import json
from collections import Counter
from collections.abc import Iterator
from io import BytesIO
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, text

from sonder.accounts.passwords import hash_password
from sonder.api.app import create_app
from sonder.api.session import COOKIE_NAME
from sonder.database.owned_rows_service import owned_by
from sonder.database.service import Base, sqlalchemy_url
from sonder.settings import Settings
from sonder.worker.app import run_worker
from tests.library.holdings import graph, holdings
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

PASSWORD = "a short sentence works"
# Who may join or has just tried to is nobody's writing and no account's.
NOT_OWNED = {"account", "invitation", "sign_in_attempt"}


@pytest.fixture
def settings(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Settings]:
    files = tmp_path_factory.mktemp("files")
    with two_signed_in_accounts() as database:
        hosted = database.model_copy(update={"files_dir": files, "hosted": True})
        _run(hosted, "UPDATE account SET password_hash = :h", h=hash_password(PASSWORD))
        yield hosted


@pytest.fixture
def me(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, MINE)


@pytest.fixture
def them(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, THEIRS)


def _run(settings: Settings, statement: str, **values: str) -> None:
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.begin() as connection:
        connection.execute(text(statement), values)
    engine.dispose()


def _rows(settings: Settings) -> Counter[str]:
    """How many rows each table has, leaving out the job queue's."""
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.connect() as connection:
        found = Counter[str]()
        for table in Base.metadata.sorted_tables:
            query = select(func.count()).select_from(table)
            found[table.name] = connection.execute(query).scalar_one()
    engine.dispose()
    return found


def _files(settings: Settings) -> set[str]:
    root = settings.files_dir
    return {str(found.relative_to(root)) for found in root.rglob("*")}


def _write_everything(client: TestClient, settings: Settings) -> None:
    for holding in holdings():
        # What AI found is written straight to the first account, which is mine.
        if holding != graph.HOLDING or client.cookies[COOKIE_NAME] == MINE:
            holding.write(client, settings)
    owner = client.get("/auth/me").json()["email"].split("@")[0]
    waiting = settings.files_dir / "imports" / owner
    waiting.mkdir(parents=True, exist_ok=True)
    (waiting / "half-read.zip").write_bytes(b"zip")


def _export(client: TestClient) -> bytes:
    """Everything the account has, but for when it was asked for."""
    with ZipFile(BytesIO(client.get("/export/json").content)) as archive:
        found = json.loads(archive.read("sonder.json"))
    del found["exported_at"]
    return json.dumps(found).encode()


def _delete(client: TestClient, password: str = PASSWORD) -> int:
    body = {"password": password}
    return client.post("/account/delete", json=body).status_code


def test_nothing_of_a_deleted_account_remains(
    me: TestClient, them: TestClient, settings: Settings
) -> None:
    _write_everything(them, settings)
    theirs, their_files = _rows(settings), _files(settings)
    their_export = _export(them)
    _write_everything(me, settings)
    assert len(_rows(settings) - theirs) > 10

    assert _delete(me) == 204
    asyncio.run(run_worker(settings, wait=False, tasks=[]))

    after = _rows(settings)
    # One account and one sign-in fewer than before anything was written.
    assert theirs - after == Counter({"account": 1, "sign_in": 1})
    assert not after - theirs
    assert _files(settings) == their_files
    assert me.get("/auth/me").status_code == 401
    assert _export(them) == their_export


def test_a_wrong_password_deletes_nothing(me: TestClient, settings: Settings) -> None:
    _write_everything(me, settings)
    before = _rows(settings)

    assert _delete(me, "not the password") == 403

    after = _rows(settings)
    assert not before - after
    assert after - before == Counter({"sign_in_attempt": 2})


def test_wrong_passwords_are_limited(me: TestClient) -> None:
    for _ in range(5):
        assert _delete(me, "not the password") == 403

    assert _delete(me) == 429


def test_deleting_needs_a_sign_in(settings: Settings) -> None:
    with TestClient(create_app(settings), cookies={COOKIE_NAME: "nobody"}) as client:
        assert _delete(client) == 401


def test_the_person_is_told_how_long_backups_keep_it(
    settings: Settings, me: TestClient
) -> None:
    assert me.get("/account/deletion").json() == {"backup_days": 30}
    own = settings.model_copy(update={"hosted": False})
    for client in signed_in(own, MINE):
        assert client.get("/account/deletion").json() == {"backup_days": None}


def test_every_table_is_either_owned_or_known_not_to_be(me: TestClient) -> None:
    """A new table that the deletion would miss fails here."""
    missed = {
        table.name
        for table in Base.metadata.sorted_tables
        if owned_by(table, 1) is None
    }
    assert missed == NOT_OWNED
