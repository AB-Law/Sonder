"""The review queue's endpoints, and that they are one account's only."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from sonder.api.features.review import CanMerge, Review
from sonder.settings import Settings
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


def test_nothing_to_review_at_first(client: TestClient) -> None:
    review = Review.model_validate(client.get("/review").json())

    assert (review.waiting, review.decided) == ([], [])
    assert [
        CanMerge.model_validate(x) for x in client.get("/review/items").json()
    ] == []


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("/review/questions/{id}/approve-new-name", None),
        ("/review/questions/{id}/approve-other-note", {"note_id": str(uuid4())}),
        ("/review/questions/{id}/unpick", {"picked_id": str(uuid4())}),
        ("/review/items/{id}/split", None),
        ("/review/merges", {"keep_id": str(uuid4()), "other_id": str(uuid4())}),
    ],
)
def test_what_is_not_there_is_refused(
    client: TestClient, stranger: TestClient, path: str, body: dict[str, str] | None
) -> None:
    for asker in (client, stranger):
        assert asker.post(path.format(id=uuid4()), json=body).status_code == 404
