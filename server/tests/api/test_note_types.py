"""The note type endpoints, through the running app."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration

ACCOUNT = {
    "name": "Test",
    "email": "test@example.com",
    "password": "a long test password",
}


def test_a_type_is_created_and_listed(client: TestClient) -> None:
    client.post("/auth/register", json=ACCOUNT)
    field: dict[str, object] = {"id": str(uuid4()), "name": "Pages", "kind": "number"}
    field["choices"] = list[str]()
    new: dict[str, object] = {
        "type_id": str(uuid4()),
        "name": f"Book {uuid4()}",
        "fields": [field],
    }
    stored: dict[str, object] = {
        "id": new["type_id"],
        "name": new["name"],
        "fields": [field],
    }

    created = client.post("/note-types", json=new)

    assert (created.status_code, created.json()) == (201, stored)
    assert stored in client.get("/note-types").json()


def test_a_refusal_has_a_status_and_repeats_nothing(client: TestClient) -> None:
    client.post("/auth/register", json=ACCOUNT)
    note = f"/notes/{uuid4()}"

    missing = client.get(f"{note}/properties")
    unfit = client.patch(f"{note}/properties", json={"values": {"x": "private"}})

    assert missing.status_code == 404
    assert unfit.status_code == 422
    assert "private" not in unfit.text
