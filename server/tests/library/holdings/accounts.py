"""Accounts. Who may sign in or join is never exported, nor are preferences."""

from fastapi.testclient import TestClient

from sonder.settings import Settings
from tests.library.holdings import Holding


def write(client: TestClient, settings: Settings) -> None:
    preferences = {"time_zone": "UTC", "theme": "system"}
    assert client.put("/preferences", json=preferences).is_success


HOLDING = Holding(
    left_out=frozenset({"account", "sign_in", "invitation", "sign_in_attempt"}),
    write=write,
)
