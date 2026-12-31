"""GR-8: the graph around a note, searched and filtered, on a real database."""

from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter

from sonder.graph.near_service import NearGraph, NearMatch
from sonder.settings import Settings
from tests.graph.test_near import linked, names, relate
from tests.spaces.test_spaces import written
from tests.spaces.test_worlds import me, settings, them

pytestmark = pytest.mark.integration

__all__ = ["me", "settings", "them"]


def narrowed(client: TestClient, note: str, **query: str) -> NearGraph:
    reply = client.get(f"/notes/{note}/near", params=query)
    assert reply.status_code == 200
    return TypeAdapter(NearGraph).validate_json(reply.content)


def found(client: TestClient, note: str, **body: str) -> NearMatch | None:
    reply = client.post(f"/notes/{note}/near/find", json=body)
    assert reply.status_code == 200
    return TypeAdapter(NearMatch | None).validate_json(reply.content)


def new_type(client: TestClient, name: str, note: str) -> str:
    type_id = str(uuid4())
    made = client.post("/note-types", json={"type_id": type_id, "name": name})
    assert made.status_code == 201
    reply = client.put(f"/notes/{note}/type", json={"type_id": type_id})
    assert reply.is_success
    return type_id


def new_tag(client: TestClient, name: str, note: str) -> str:
    tag_id = str(uuid4())
    assert client.post("/tags", json={"id": tag_id, "name": name}).status_code == 201
    assert client.put(f"/tags/{tag_id}/notes/{note}").status_code == 204
    return tag_id


def test_grph_6_type_tag_and_links_alone_and_together(
    me: TestClient, settings: Settings
) -> None:
    centre, typed, tagged, by_ai = (
        written(me, words)
        for words in ("The river", "A heron", "Weir", "A buried river")
    )
    linked(me, centre, typed)
    linked(me, typed, tagged)
    relate(settings, centre, by_ai)
    bird = new_type(me, "Bird", typed)
    water = new_tag(me, "water", tagged)

    assert names(narrowed(me, centre, type=bird)) == ["The river", "A heron"]
    # The way to it does not match, so it has no line.
    by_tag = narrowed(me, centre, tag=water)
    assert (names(by_tag), by_tag.links, by_tag.total) == (["The river", "Weir"], (), 1)
    by_links = narrowed(me, centre, by="ai")
    assert names(by_links) == ["The river", "A buried river"]
    assert [link.origin for link in by_links.links] == ["ai"]
    assert set(names(narrowed(me, centre, by="you"))) == {
        "The river",
        "A heron",
        "Weir",
    }
    assert names(narrowed(me, centre, type="note")) == [
        "The river",
        "A buried river",
        "Weir",
    ]
    # Together, with nothing that matches, and cleared.
    assert names(narrowed(me, centre, type=bird, tag=water)) == ["The river"]
    assert names(narrowed(me, centre, type=bird, by="ai")) == ["The river"]
    assert narrowed(me, centre).total == 3


def test_search_finds_a_name_among_what_the_filters_leave(me: TestClient) -> None:
    centre, first, second = (
        written(me, words) for words in ("Centre", "Grey HERON", "Heron nest")
    )
    linked(me, centre, first)
    linked(me, centre, second)
    bird = new_type(me, "Bird", second)

    anything = found(me, centre, name="heron")
    assert anything is not None
    assert str(anything.note_id) in (first, second)
    assert found(me, centre, name="heron", type=bird) == NearMatch(
        note_id=UUID(second), after=0
    )
    assert found(me, centre, name="otter") is None
    assert found(me, centre, name="heron", by="ai") is None


def test_another_account_cannot_narrow_or_search_it(
    me: TestClient, them: TestClient
) -> None:
    centre, other = written(me, "Mine"), written(me, "Also mine")
    linked(me, centre, other)
    water = new_tag(me, "water", other)
    theirs = written(them, "Theirs")

    reply = them.post(f"/notes/{centre}/near/find", json={"name": "Also"})
    assert reply.status_code == 404
    assert names(narrowed(them, theirs, tag=water)) == ["Theirs"]
    assert found(them, theirs, name="Also") is None
