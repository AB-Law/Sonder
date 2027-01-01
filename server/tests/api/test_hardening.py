"""What a hosted server shuts off, and changes sent from another site (HOST-16)."""

import pytest
from fastapi.testclient import TestClient

from sonder.api.app import create_app
from sonder.settings import Settings

PAGES = ("/docs", "/redoc", "/openapi.json")


@pytest.mark.parametrize("page", PAGES)
def test_a_hosted_server_has_no_api_page(page: str) -> None:
    with TestClient(create_app(Settings(hosted=True))) as client:
        assert client.get(page).status_code in (401, 404)


@pytest.mark.parametrize("site", ["cross-site", "same-site"])
def test_a_change_from_another_page_is_refused(site: str) -> None:
    with TestClient(create_app()) as client:
        sent = client.post("/auth/sign-out", headers={"Sec-Fetch-Site": site})

        assert sent.status_code == 403


@pytest.mark.parametrize("site", ["same-origin", "none"])
def test_the_apps_own_changes_go_through(site: str) -> None:
    with TestClient(create_app()) as client:
        sent = client.post("/auth/sign-out", headers={"Sec-Fetch-Site": site})

        assert sent.status_code == 204


@pytest.mark.parametrize("address", ["/health", "/notes", "/no-such-page"])
def test_every_reply_says_not_to_guess_its_kind(address: str) -> None:
    with TestClient(create_app()) as client:
        reply = client.get(address)

        assert reply.headers.get_list("x-content-type-options") == ["nosniff"]
