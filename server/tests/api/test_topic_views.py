"""CL-2: views on one topic through the web API, with two accounts."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from tests.api.test_view_finding import client, stranger, two_accounts

__all__ = ["client", "stranger", "two_accounts"]

pytestmark = pytest.mark.integration


def test_a_note_with_no_views_lists_none(client: TestClient) -> None:
    assert client.get(f"/notes/{uuid4()}/views").json() == []


def test_an_unknown_view_cannot_be_rejected_or_taken_back(
    client: TestClient, stranger: TestClient
) -> None:
    route = f"/views/{uuid4()}/rejection"

    assert client.post(route).status_code == 404
    assert client.delete(route).status_code == 404
    assert stranger.post(route).status_code == 404
