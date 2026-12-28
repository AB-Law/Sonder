"""Where the boxes on a note's map are, through the web API on a real database."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from sonder.settings import Settings
from tests.graph.test_links import Written, delete_for_good, link
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    with two_signed_in_accounts() as settings:
        yield settings


@pytest.fixture
def client(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, MINE)


@pytest.fixture
def stranger(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, THEIRS)


def place(client: TestClient, on: Written, box: Written, x: float, y: float) -> int:
    path = f"/notes/{on.id}/map/{box.id}"
    return client.put(path, json={"x": x, "y": y}).status_code


def placed(client: TestClient, on: Written) -> dict[str, tuple[float, float]]:
    boxes = client.get(f"/notes/{on.id}/map").json()
    return {box["note_id"]: (box["x"], box["y"]) for box in boxes}


def test_positions_survive_a_restart(
    client: TestClient, two_accounts: Settings
) -> None:
    a, b = Written(client, "A"), Written(client, "B")
    assert place(client, a, b, 120.5, -40) == 200
    assert place(client, a, a, 0, 0) == 200

    for restarted in signed_in(two_accounts, MINE):
        assert placed(restarted, a) == {str(b.id): (120.5, -40), str(a.id): (0, 0)}


def test_moving_a_box_again_changes_it_on_that_map_only(client: TestClient) -> None:
    a, b = Written(client, "A"), Written(client, "B")
    place(client, a, b, 1, 2)
    place(client, b, b, 3, 4)

    place(client, a, b, 5, 6)

    assert placed(client, a) == {str(b.id): (5, 6)}
    assert placed(client, b) == {str(b.id): (3, 4)}


def test_deleting_a_link_removes_no_note_and_keeps_the_box(client: TestClient) -> None:
    a, b = Written(client, "A"), Written(client, "B")
    sent = link(a, b)
    client.post("/links", json=sent)
    place(client, a, b, 7, 8)

    assert client.delete(f"/links/{sent['link_id']}").status_code == 204

    assert client.get(f"/notes/{a.id}").status_code == 200
    assert client.get(f"/notes/{b.id}").status_code == 200
    assert placed(client, a) == {str(b.id): (7, 8)}


def test_deleting_a_note_takes_its_own_map_with_it(
    client: TestClient, two_accounts: Settings
) -> None:
    a, b = Written(client, "A"), Written(client, "B")
    place(client, a, b, 1, 1)
    place(client, b, a, 2, 2)

    delete_for_good(two_accounts, a)

    assert client.get(f"/notes/{a.id}/map").status_code == 404
    assert placed(client, b) == {str(a.id): (2, 2)}


def test_a_position_needs_your_notes_and_a_sensible_place(client: TestClient) -> None:
    a = Written(client, "A")
    nowhere = f"/notes/{a.id}/map/{uuid4()}"
    path = f"/notes/{a.id}/map/{a.id}"

    replies = [
        client.put(nowhere, json={"x": 0, "y": 0}),
        client.put(path, json={"x": 100_001, "y": 0}),
        client.put(path, json={"x": 0}),
        client.put(path, content='{"x": NaN, "y": 0}'),
        client.get(f"/notes/{uuid4()}/map"),
    ]

    assert [reply.status_code for reply in replies] == [404, 422, 422, 422, 404]
    assert placed(client, a) == {}


def test_another_account_cannot_see_or_change_a_map(
    client: TestClient, stranger: TestClient
) -> None:
    a, b = Written(client, "private a"), Written(client, "private b")
    theirs = Written(stranger, "their note")
    place(client, a, b, 9, 9)

    codes = [
        place(stranger, a, b, 0, 0),
        place(stranger, a, theirs, 0, 0),
        place(stranger, theirs, b, 0, 0),
        stranger.get(f"/notes/{a.id}/map").status_code,
    ]

    assert codes == [404, 404, 404, 404]
    assert placed(client, a) == {str(b.id): (9, 9)}
