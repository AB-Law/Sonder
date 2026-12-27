import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from sonder.api.app import create_app
from sonder.api.session import PUBLIC_PATHS


def protected_routes(app: FastAPI) -> list[tuple[str, str]]:
    return [
        (method, path)
        for path, methods in app.openapi()["paths"].items()
        for method in methods
        if path not in PUBLIC_PATHS
    ]


def test_acct_12_every_route_but_the_public_ones_needs_a_sign_in() -> None:
    app = create_app()

    @app.get("/added-later")
    async def added_later() -> str:
        return "private"

    routes = protected_routes(app)

    assert ("get", "/added-later") in routes
    assert ("get", "/auth/me") in routes
    with TestClient(app) as client:
        for method, path in routes:
            assert client.request(method, path).status_code == 401, path


@pytest.mark.parametrize("path", ["/health", "/docs", "/openapi.json"])
def test_acct_13_health_and_the_api_description_stay_open(path: str) -> None:
    with TestClient(create_app()) as client:
        assert client.get(path).status_code == 200
