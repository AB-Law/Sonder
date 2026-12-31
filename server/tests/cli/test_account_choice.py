"""With several accounts, a command is told which one it acts on."""

import asyncio
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from sonder.accounts.invitations_service import Invitations
from sonder.api.app import create_app
from sonder.cli import account_choice, queue_ai, reset_password
from sonder.database.service import Database
from sonder.settings import Settings
from tests.cli.test_reset_password import NEW, OLD, typing
from tests.conftest import empty_database, migrate

pytestmark = pytest.mark.integration


@pytest.fixture
def two_people() -> Iterator[Settings]:
    with empty_database() as settings:
        migrate(settings)
        hosted = settings.model_copy(update={"hosted": True})
        with TestClient(create_app(hosted)) as client:
            for name in ("asha", "bala"):
                code = asyncio.run(make_invitation(hosted))
                person = {"name": name, "email": f"{name}@example.com"}
                sent = {**person, "password": OLD, "invitation": code}
                assert client.post("/auth/register", json=sent).status_code == 201
        yield hosted


async def make_invitation(settings: Settings) -> str:
    database = Database(settings.database_url)
    try:
        return (await Invitations(database).make()).get_secret_value()
    finally:
        await database.close()


def can_sign_in(settings: Settings, name: str, password: str) -> bool:
    credentials = {"email": f"{name}@example.com", "password": password}
    with TestClient(create_app(settings)) as client:
        return client.post("/auth/sign-in", json=credentials).status_code == 200


@pytest.mark.parametrize(
    ("email", "reason"),
    [(None, account_choice.WHICH), ("who@example.com", account_choice.UNKNOWN)],
)
def test_acct_28_without_a_known_account_a_command_does_nothing(
    two_people: Settings,
    capsys: pytest.CaptureFixture[str],
    email: str | None,
    reason: str,
) -> None:
    assert reset_password.run(two_people, typing(), email) == 1
    assert queue_ai.run(two_people, email) == 1

    assert capsys.readouterr().err.count(reason) == 2
    assert can_sign_in(two_people, "asha", OLD)


def test_acct_29_only_the_named_accounts_password_is_reset(
    two_people: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    status = reset_password.run(two_people, typing(NEW, NEW), "Bala@example.com")

    assert status == 0
    assert "Account: bala@example.com" in capsys.readouterr().out
    assert can_sign_in(two_people, "bala", NEW)
    assert can_sign_in(two_people, "asha", OLD)


@pytest.mark.parametrize(
    ("arguments", "email", "rest"),
    [
        (["export.zip"], None, ("export.zip",)),
        (
            ["--account", "a@example.com", "export.zip"],
            "a@example.com",
            ("export.zip",),
        ),
        (["export.zip", "--account"], None, ("export.zip", "--account")),
    ],
)
def test_acct_30_the_account_is_taken_out_of_the_arguments(
    arguments: list[str], email: str | None, rest: tuple[str, ...]
) -> None:
    chosen = account_choice.split_account(arguments)

    assert (chosen.email, chosen.rest) == (email, rest)
