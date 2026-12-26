import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from sonder.api.app import create_app
from sonder.api.health import health_router


class FakeDatabase:
    def __init__(self, *, reachable: bool) -> None:
        self._reachable = reachable

    async def is_reachable(self) -> bool:
        return self._reachable


def client_for(*, reachable: bool) -> TestClient:
    app = FastAPI()
    app.include_router(health_router(FakeDatabase(reachable=reachable)))
    return TestClient(app)


@pytest.mark.parametrize(
    ("reachable", "code", "status"),
    [(True, 200, "ok"), (False, 503, "unavailable")],
)
def test_ready_reports_the_database(reachable: bool, code: int, status: str) -> None:
    response = client_for(reachable=reachable).get("/health/ready")

    assert response.status_code == code
    assert response.json() == {"status": status}


def test_alive_does_not_need_the_database() -> None:
    response = client_for(reachable=False).get("/health")

    assert response.status_code == 200


def test_the_real_app_starts_and_stops() -> None:
    with TestClient(create_app()) as client:
        assert client.get("/health").json() == {"status": "ok"}
