"""What is planned on which day."""

from uuid import uuid4

from fastapi.testclient import TestClient

from sonder.settings import Settings
from tests.library.holdings import Holding


def write(client: TestClient, settings: Settings) -> None:
    timed = {"day": "2026-12-01", "starts": "09:00", "ends": "10:00", "title": "Write"}
    assert client.put(f"/schedule/{uuid4()}", json=timed).is_success
    all_day = {"day": "2026-12-02", "title": "Away"}
    assert client.put(f"/schedule/{uuid4()}", json=all_day).is_success


HOLDING = Holding(exported=frozenset({"schedule_entry"}), write=write)
