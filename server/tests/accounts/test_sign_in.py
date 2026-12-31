import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings

pytestmark = pytest.mark.integration

PASSWORD = "correct horse battery"
ACCOUNT = {"name": "Sam", "email": "sam@example.com"}
REGISTRATION = {**ACCOUNT, "password": PASSWORD}


def sign_in(client: TestClient, email: str, password: str) -> tuple[int, object]:
    response = client.post("/auth/sign-in", json={"email": email, "password": password})
    return response.status_code, response.json()


def test_acct_5_register_sign_out_and_sign_in_again(client: TestClient) -> None:
    assert client.get("/auth/registration").json() == {
        "open": True,
        "invitation_needed": False,
    }
    registered = client.post("/auth/register", json=REGISTRATION)
    assert (registered.status_code, registered.json()) == (201, ACCOUNT)
    assert client.get("/auth/me").json() == ACCOUNT
    assert client.get("/auth/registration").json() == {
        "open": False,
        "invitation_needed": False,
    }

    assert client.post("/auth/sign-out").status_code == 204
    assert client.get("/auth/me").status_code == 401

    assert sign_in(client, "SAM@example.com", PASSWORD) == (200, ACCOUNT)
    assert client.get("/auth/me").json() == ACCOUNT


def test_acct_6_a_second_registration_is_refused(client: TestClient) -> None:
    client.post("/auth/register", json=REGISTRATION)
    client.cookies.clear()

    second = client.post(
        "/auth/register", json={**REGISTRATION, "email": "other@example.com"}
    )

    assert second.status_code == 409
    assert "set-cookie" not in second.headers


def test_acct_7_a_refusal_does_not_say_which_part_was_wrong(
    client: TestClient,
) -> None:
    before_registering = sign_in(client, "sam@example.com", PASSWORD)
    client.post("/auth/register", json=REGISTRATION)

    wrong_password = sign_in(client, "sam@example.com", "not the password!")
    wrong_email = sign_in(client, "who@example.com", PASSWORD)

    refusal = (401, {"detail": "Wrong email or password."})
    assert before_registering == wrong_password == wrong_email == refusal


def test_acct_8_the_cookie_is_hidden_from_scripts_and_other_sites(
    client: TestClient,
) -> None:
    cookie = client.post("/auth/register", json=REGISTRATION).headers["set-cookie"]

    assert "HttpOnly" in cookie
    assert "SameSite=strict" in cookie
    assert "Max-Age=2592000" in cookie


def test_acct_9_a_signed_out_cookie_no_longer_works(client: TestClient) -> None:
    client.post("/auth/register", json=REGISTRATION)
    copied = dict(client.cookies)
    client.post("/auth/sign-out")
    client.cookies.update(copied)

    assert client.get("/auth/me").status_code == 401


def test_acct_10_a_sign_in_ends_when_it_expires(
    client: TestClient, migrated_database: Settings
) -> None:
    client.post("/auth/register", json=REGISTRATION)
    engine = create_engine(sqlalchemy_url(migrated_database.database_url))
    with engine.begin() as connection:
        connection.execute(text("UPDATE sign_in SET expires_at = now()"))
    engine.dispose()

    assert client.get("/auth/me").status_code == 401


def test_acct_11_no_password_appears_in_logs_or_replies(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    too_short = "tiny secret"

    replies = [
        client.post("/auth/register", json={**ACCOUNT, "password": too_short}),
        client.post("/auth/register", json={"password": PASSWORD}),
        client.post("/auth/register", json=REGISTRATION),
        client.post("/auth/sign-in", json={"password": PASSWORD}),
    ]
    sign_in(client, "sam@example.com", PASSWORD)

    assert [reply.status_code for reply in replies] == [422, 422, 201, 422]
    everything = caplog.text + "".join(reply.text for reply in replies)
    assert PASSWORD not in everything
    assert too_short not in everything
