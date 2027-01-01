"""GR-6: the groups of 5,000 notes and 30,000 links come back quickly."""

import gc
import time
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter

from sonder.graph.cluster_schemas import Clusters, OpenCluster
from sonder.settings import Settings
from tests.graph.test_near_speed import filled
from tests.two_accounts import MINE, signed_in, two_signed_in_accounts

pytestmark = [pytest.mark.integration, pytest.mark.speed]


@pytest.fixture(scope="module")
def two_accounts() -> Iterator[Settings]:
    with two_signed_in_accounts() as settings:
        yield settings


@pytest.fixture
def client(two_accounts: Settings) -> Iterator[TestClient]:
    yield from signed_in(two_accounts, MINE)


def timed(client: TestClient, path: str) -> tuple[bytes, float]:
    # So that the clock does not pay for the thousands of rows made before.
    gc.collect()
    started = time.perf_counter()
    reply = client.get(path)
    took = time.perf_counter() - started
    print(f"{path}: {took:.3f} seconds, {len(reply.content)} bytes")
    assert reply.status_code == 200
    return reply.content, took


def test_5000_notes_and_30000_links_are_quick(
    client: TestClient, two_accounts: Settings
) -> None:
    filled(two_accounts)

    body, took = timed(client, "/graph/clusters")
    graph = TypeAdapter(Clusters).validate_json(body)
    assert graph.notes_total == 5_000
    assert took < 2
    largest = graph.groups[0]

    body, took = timed(client, f"/graph/clusters/{largest.id}")
    inside = TypeAdapter(OpenCluster).validate_json(body)
    assert len(inside.notes) == min(largest.count, 400)
    assert took < 0.5
