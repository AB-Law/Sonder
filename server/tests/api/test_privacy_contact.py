"""HOST-15: the privacy page's contact is read with no sign-in."""

from fastapi.testclient import TestClient

from sonder.api.app import create_app
from sonder.settings import Settings


def test_anyone_can_read_the_contact() -> None:
    client = TestClient(create_app(Settings(contact=" help@sonder.example ")))

    reply = client.get("/privacy-contact")

    assert reply.status_code == 200
    assert reply.json() == {"contact": "help@sonder.example"}


def test_it_is_empty_when_none_is_set() -> None:
    client = TestClient(create_app(Settings(contact="")))

    assert client.get("/privacy-contact").json() == {"contact": ""}
