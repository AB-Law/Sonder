"""GR-4: a space's graph, through the web API on a real database."""

from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import JsonValue, TypeAdapter

from sonder.graph.space_graph_service import SpaceGraph, SpaceMatch
from sonder.settings import Settings
from tests.graph.test_near import linked, relate
from tests.graph.test_near_filters import new_tag, new_type
from tests.spaces.test_spaces import new_space, written
from tests.spaces.test_worlds import add, character, me, separate, settings, them

pytestmark = pytest.mark.integration

__all__ = ["me", "settings", "them"]

Space = dict[str, JsonValue]


def graph_of(client: TestClient, space: Space, **query: str) -> SpaceGraph:
    reply = client.get(f"/spaces/{space['id']}/graph", params=query)
    assert reply.status_code == 200
    return TypeAdapter(SpaceGraph).validate_json(reply.content)


def names(graph: SpaceGraph) -> set[str]:
    return {note.name for note in graph.notes}


def found(client: TestClient, space: Space, **body: str) -> SpaceMatch | None:
    reply = client.post(f"/spaces/{space['id']}/graph/find", json=body)
    assert reply.status_code == 200
    return TypeAdapter(SpaceMatch | None).validate_json(reply.content)


def test_grph_3_a_separate_story_shows_nothing_from_another_world(
    me: TestClient,
) -> None:
    story_a, story_b = new_space(me, "story"), new_space(me, "story")
    assert separate(me, story_a).is_success
    assert separate(me, story_b).is_success
    king = character(me, story_a, "King A")
    queen = character(me, story_a, "Queen A")
    other = character(me, story_b, "King B")
    real = written(me, "Ashoka")
    kept = linked(me, king, queen)
    # "Based on" is the one kind that leaves a world.
    linked(me, king, real)
    linked(me, other, real)

    graph = graph_of(me, story_a)

    assert names(graph) == {"King A", "Queen A"}
    assert [link.id for link in graph.links] == [UUID(kept)]
    assert (graph.total, graph.next) == (2, None)
    assert found(me, story_a, name="Ashoka") is None
    assert found(me, story_a, name="King B") is None


def test_a_note_in_two_shared_spaces_is_in_each_graph_with_that_spaces_links(
    me: TestClient,
) -> None:
    first, second = new_space(me), new_space(me)
    both = character(me, first, "Both")
    assert add(me, second, both).status_code == 204
    linked(me, both, character(me, first, "Only first"))
    linked(me, both, character(me, second, "Only second"))
    character(me, first, "Alone")
    linked(me, both, written(me, "In no space"))

    assert names(graph_of(me, first)) == {"Both", "Only first", "Alone"}
    assert len(graph_of(me, first).links) == 1
    assert names(graph_of(me, second)) == {"Both", "Only second"}
    assert len(graph_of(me, second).links) == 1


def test_a_removed_space_and_another_accounts_space_are_not_there(
    me: TestClient, them: TestClient
) -> None:
    space = new_space(me)
    character(me, space, "Mine")

    assert them.get(f"/spaces/{space['id']}/graph").status_code == 404
    reply = them.post(f"/spaces/{space['id']}/graph/find", json={"name": "Mine"})
    assert reply.status_code == 404
    assert me.delete(f"/spaces/{space['id']}").status_code == 204
    assert me.get(f"/spaces/{space['id']}/graph").status_code == 404
    assert me.get(f"/spaces/{uuid4()}/graph").status_code == 404


def test_search_and_filters(me: TestClient, settings: Settings) -> None:
    space = new_space(me)
    river = character(me, space, "The river")
    heron = character(me, space, "A heron")
    buried = character(me, space, "A buried river")
    weir = character(me, space, "Weir")
    linked(me, river, heron)
    relate(settings, river, buried)
    bird = new_type(me, "Bird", heron)
    water = new_tag(me, "water", weir)

    assert names(graph_of(me, space, type=bird)) == {"A heron"}
    assert names(graph_of(me, space, tag=water)) == {"Weir"}
    by_ai = graph_of(me, space, by="ai")
    assert names(by_ai) == {"The river", "A buried river"}
    assert [link.origin for link in by_ai.links] == ["ai"]
    assert names(graph_of(me, space, by="you")) == {"The river", "A heron"}
    assert found(me, space, name="buried") == SpaceMatch(note_id=UUID(buried), after=2)
    assert found(me, space, name="buried", by="you") is None
