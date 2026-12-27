"""The tag and collection endpoints, through the running app."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from tests.notes.builders import new_note

pytestmark = pytest.mark.integration

ACCOUNT = {
    "name": "Test",
    "email": "test@example.com",
    "password": "a long test password",
}


@pytest.mark.parametrize("plural", ["tags", "collections"])
def test_a_note_is_put_in_a_group_and_the_group_removed(
    client: TestClient, plural: str
) -> None:
    client.post("/auth/register", json=ACCOUNT)
    note = new_note((uuid4(), "A note"))
    client.post("/notes", json=note.model_dump(mode="json"))
    group = {"id": str(uuid4()), "name": f"Work {uuid4()}"}
    member = f"/{plural}/{group['id']}/notes/{note.note_id}"

    created = client.post(f"/{plural}", json=group)
    added = client.put(member)

    assert (created.status_code, created.json()) == (201, group)
    assert added.status_code == 204
    assert client.get(f"/notes/{note.note_id}/{plural}").json() == [group]
    assert client.delete(f"/{plural}/{group['id']}").status_code == 204
    assert client.put(member).status_code == 404
    assert client.get(f"/notes/{note.note_id}").status_code == 200
