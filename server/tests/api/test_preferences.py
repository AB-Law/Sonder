"""The preference endpoints, through the running app."""

import pytest
from fastapi.testclient import TestClient

from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

ACCOUNT = {
    "name": "Test",
    "email": "test@example.com",
    "password": "a long test password",
}
UNSET = {"theme": "system", "time_zone": None}
CHOSEN = {"theme": "dark", "time_zone": "Asia/Kolkata"}


@pytest.fixture
def registered(client: TestClient) -> TestClient:
    client.post("/auth/register", json=ACCOUNT)
    return client


def test_acct_14_a_new_account_follows_the_computer(registered: TestClient) -> None:
    assert registered.get("/preferences").json() == UNSET


def test_acct_15_the_choice_survives_signing_out(registered: TestClient) -> None:
    registered.put("/preferences", json=CHOSEN)
    registered.post("/auth/sign-out")
    assert registered.get("/preferences").status_code == 401

    registered.post("/auth/sign-in", json=ACCOUNT)

    assert registered.get("/preferences").json() == CHOSEN


# Browsers still send some old names.
@pytest.mark.parametrize("zone", ["Asia/Calcutta", "UTC"])
def test_acct_16_old_and_plain_zone_names_are_accepted(
    registered: TestClient, zone: str
) -> None:
    chosen = {"theme": "light", "time_zone": zone}

    assert registered.put("/preferences", json=chosen).status_code == 200


@pytest.mark.parametrize(
    "bad",
    [
        {"theme": "dark", "time_zone": "Mars/Olympus_Mons"},
        {"theme": "dark", "time_zone": "localtime"},
        {"theme": "dark", "time_zone": "../etc/passwd"},
        {"theme": "purple", "time_zone": "UTC"},
    ],
)
def test_acct_17_an_unknown_time_zone_or_theme_is_refused(
    registered: TestClient, bad: dict[str, str]
) -> None:
    response = registered.put("/preferences", json=bad)

    assert response.status_code == 422
    assert registered.get("/preferences").json() == UNSET


def test_acct_18_one_account_cannot_see_or_change_anothers() -> None:
    with two_signed_in_accounts() as settings:
        for mine in signed_in(settings, MINE):
            mine.put("/preferences", json=CHOSEN)
        for theirs in signed_in(settings, THEIRS):
            assert theirs.get("/preferences").json() == UNSET
            theirs.put("/preferences", json={"theme": "light", "time_zone": "UTC"})
        for mine in signed_in(settings, MINE):
            assert mine.get("/preferences").json() == CHOSEN
