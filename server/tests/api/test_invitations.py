"""Who may sign up to a hosted server, and how often a password can be tried."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sonder.api.app import create_app
from sonder.api.session import ACCOUNT_HEADER, CHANGED_HEADER
from sonder.cli import invite
from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from tests.api.test_hosted import PASSWORD, invitation, join, person
from tests.conftest import empty_database, migrate

pytestmark = pytest.mark.integration

WRONG = {"email": "asha@example.com", "password": "not the password at all"}
RIGHT = {"email": "asha@example.com", "password": PASSWORD}


@pytest.fixture
def hosted() -> Iterator[Settings]:
    with empty_database() as settings:
        migrate(settings)
        yield settings.model_copy(update={"hosted": True})


def run_sql(settings: Settings, statement: str) -> None:
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.begin() as connection:
        connection.execute(text(statement))
    engine.dispose()


def test_host_5_a_sign_up_needs_an_invitation_nobody_has_used(
    hosted: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    with TestClient(create_app(hosted)) as client:
        assert client.get("/auth/registration").json()["invitation_needed"]
        assert client.post("/auth/register", json=person("asha")).status_code == 403
        join(client, "asha", "made up", expect=403)
        code = invitation(hosted, capsys)
        join(client, "asha", code)
        client.cookies.clear()

        join(client, "bala", code, expect=403)


def test_host_5_an_expired_invitation_is_refused(
    hosted: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    code = invitation(hosted, capsys)
    run_sql(hosted, "UPDATE invitation SET expires_at = now()")
    with TestClient(create_app(hosted)) as client:
        join(client, "asha", code, expect=403)


def test_host_5_many_wrong_invitations_are_refused_for_a_while(
    hosted: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    code = invitation(hosted, capsys)
    with TestClient(create_app(hosted)) as client:
        for _ in range(10):
            join(client, "asha", "guess", expect=403)

        join(client, "asha", code, expect=429)


def test_host_6_many_wrong_passwords_are_refused_for_a_while(
    hosted: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    with TestClient(create_app(hosted)) as client:
        join(client, "asha", invitation(hosted, capsys))
        for _ in range(5):
            assert client.post("/auth/sign-in", json=WRONG).status_code == 401

        assert client.post("/auth/sign-in", json=RIGHT).status_code == 429
        run_sql(hosted, "UPDATE sign_in_attempt SET at = at - interval '15 minutes'")
        assert client.post("/auth/sign-in", json=RIGHT).status_code == 200


def test_host_6_wrong_tries_from_elsewhere_do_not_lock_you_out(
    hosted: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    app = create_app(hosted)
    with (
        TestClient(app) as own,
        TestClient(app, client=("203.0.113.9", 1)) as stranger,
    ):
        join(own, "asha", invitation(hosted, capsys))
        for _ in range(6):
            stranger.post("/auth/sign-in", json=WRONG)

        assert own.post("/auth/sign-in", json=RIGHT).status_code == 200


def test_host_6_a_right_password_starts_the_count_again(
    hosted: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    with TestClient(create_app(hosted)) as client:
        join(client, "asha", invitation(hosted, capsys))
        for _ in range(3):
            for _ in range(4):
                client.post("/auth/sign-in", json=WRONG)
            assert client.post("/auth/sign-in", json=RIGHT).status_code == 200


def test_a_copy_that_is_not_hosted_makes_no_invitations(
    hosted: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    alone = hosted.model_copy(update={"hosted": False})

    assert invite.run(alone) == 1
    assert invite.NOT_HOSTED in capsys.readouterr().err


def test_a_screen_of_one_account_cannot_write_into_another(
    hosted: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    with TestClient(create_app(hosted)) as client:
        join(client, "asha", invitation(hosted, capsys))
        join(client, "bala", invitation(hosted, capsys))
        # The cookie is now bala's. An old tab still shows asha.
        old_tab = {ACCOUNT_HEADER: "asha%40example.com"}
        preferences = {"time_zone": "UTC", "theme": "dark"}

        refused = client.put("/preferences", json=preferences, headers=old_tab)

        assert refused.status_code == 401
        assert refused.headers[CHANGED_HEADER] == "true"
        assert client.get("/preferences").json()["theme"] == "system"
        own_tab = {ACCOUNT_HEADER: "bala%40example.com"}
        saved = client.put("/preferences", json=preferences, headers=own_tab)
        assert saved.status_code == 200


def test_host_16_one_place_cannot_go_through_email_after_email(
    hosted: Settings,
) -> None:
    with TestClient(create_app(hosted)) as client:
        for number in range(30):
            wrong = {**WRONG, "email": f"{number}@example.com"}
            assert client.post("/auth/sign-in", json=wrong).status_code == 401

        assert client.post("/auth/sign-in", json=WRONG).status_code == 429
