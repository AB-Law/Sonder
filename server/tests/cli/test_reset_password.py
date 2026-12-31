"""Resetting a forgotten password with the command on the host computer."""

import logging
import subprocess
import sys
from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from sonder.cli import reset_password
from sonder.settings import Settings
from tests.conftest import SERVER
from tests.notes.builders import document

OLD = "correct horse battery"
NEW = "a brand new sentence here"
EMAIL = "sam@example.com"


def typing(*answers: str) -> reset_password.Ask:
    remaining: Iterator[str] = iter(answers)
    return lambda _prompt: next(remaining)


def register(client: TestClient) -> None:
    client.post("/auth/register", json={"name": "Sam", "email": EMAIL, "password": OLD})


def can_sign_in(client: TestClient, password: str) -> bool:
    reply = client.post("/auth/sign-in", json={"email": EMAIL, "password": password})
    return reply.status_code == 200


def run_without_a_terminal(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 -- our own module, with fixed arguments.
        [sys.executable, "-m", "sonder.cli.reset_password", *arguments],
        cwd=SERVER,
        input=f"{NEW}\n{NEW}\n",
        capture_output=True,
        text=True,
        # No controlling terminal, so the prompt cannot hide what is typed.
        start_new_session=True,
        timeout=60,
        check=False,
    )


def test_acct_20_an_argument_is_refused_and_not_repeated() -> None:
    result = run_without_a_terminal(NEW)

    assert result.returncode == 2
    assert NEW not in result.stdout + result.stderr


@pytest.mark.integration
def test_acct_21_the_new_password_works_and_the_old_one_does_not(
    client: TestClient, migrated_database: Settings
) -> None:
    register(client)

    status = reset_password.run(migrated_database, typing(NEW, NEW))

    assert status == 0
    assert not can_sign_in(client, OLD)
    assert can_sign_in(client, NEW)


@pytest.mark.integration
def test_acct_22_every_open_sign_in_ends(
    client: TestClient, migrated_database: Settings
) -> None:
    register(client)
    first = dict(client.cookies)
    client.cookies.clear()
    can_sign_in(client, OLD)
    second = dict(client.cookies)

    reset_password.run(migrated_database, typing(NEW, NEW))

    for cookies in (first, second):
        client.cookies.clear()
        client.cookies.update(cookies)
        assert client.get("/auth/me").status_code == 401


@pytest.mark.integration
def test_acct_23_every_note_is_still_there(
    client: TestClient, migrated_database: Settings
) -> None:
    register(client)
    sent = {
        "note_id": str(uuid4()),
        "version_id": str(uuid4()),
        "content": document((uuid4(), "kept words")),
    }
    client.post("/notes", json=sent)
    path = f"/notes/{sent['note_id']}"
    before = client.get(path).json()

    reset_password.run(migrated_database, typing(NEW, NEW))
    can_sign_in(client, NEW)

    assert client.get(path).json() == before


@pytest.mark.integration
@pytest.mark.parametrize(
    ("answers", "reason"),
    [
        (("tiny secret", "tiny secret"), reset_password.RULE),
        (("x" * 1025, "x" * 1025), reset_password.RULE),
        ((NEW, NEW + "?"), "not the same"),
    ],
)
def test_acct_24_a_refused_password_leaves_the_old_one_working(
    client: TestClient,
    migrated_database: Settings,
    capsys: pytest.CaptureFixture[str],
    answers: tuple[str, str],
    reason: str,
) -> None:
    register(client)

    status = reset_password.run(migrated_database, typing(*answers))

    assert status == 1
    assert reason in capsys.readouterr().err
    assert client.get("/auth/me").status_code == 200
    assert can_sign_in(client, OLD)


@pytest.mark.integration
def test_acct_25_with_no_account_it_says_so_and_asks_nothing(
    client: TestClient,
    migrated_database: Settings,
    capsys: pytest.CaptureFixture[str],
) -> None:
    status = reset_password.run(migrated_database, typing())

    assert status == 1
    assert reset_password.NO_ACCOUNT in capsys.readouterr().err
    assert client.get("/auth/registration").json() == {
        "open": True,
        "invitation_needed": False,
    }


@pytest.mark.integration
def test_acct_26_no_password_is_printed_or_logged(
    client: TestClient,
    migrated_database: Settings,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    register(client)

    reset_password.run(migrated_database, typing("tiny secret", "tiny secret"))
    reset_password.run(migrated_database, typing(NEW, NEW))

    printed = capsys.readouterr()
    everything = printed.out + printed.err + caplog.text
    assert NEW not in everything
    assert "tiny secret" not in everything


@pytest.mark.integration
def test_acct_27_without_a_way_to_hide_typing_nothing_changes(
    client: TestClient,
    migrated_database: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    register(client)
    monkeypatch.setenv("SONDER_DATABASE_URL", str(migrated_database.database_url))

    result = run_without_a_terminal()

    assert result.returncode == 1
    assert reset_password.NOT_HIDDEN in result.stderr
    assert NEW not in result.stdout + result.stderr
    assert can_sign_in(client, OLD)
