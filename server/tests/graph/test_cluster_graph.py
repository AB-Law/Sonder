"""GR-6: the graph of everything, through the web API on a real database."""

from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter

from sonder.graph.cluster_schemas import (
    ClusterKind,
    ClusterMatch,
    Clusters,
    OpenCluster,
)
from sonder.settings import Settings
from tests.graph.test_near import linked, relate
from tests.graph.test_near_filters import new_tag, new_type
from tests.spaces.test_spaces import new_space, written
from tests.spaces.test_worlds import character, me, separate, settings, them

pytestmark = pytest.mark.integration

__all__ = ["me", "settings", "them"]


def everything(client: TestClient, **query: str) -> Clusters:
    reply = client.get("/graph/clusters", params=query)
    assert reply.status_code == 200
    return TypeAdapter(Clusters).validate_json(reply.content)


def opened(client: TestClient, group: object, **query: str) -> OpenCluster:
    reply = client.get(f"/graph/clusters/{group}", params=query)
    assert reply.status_code == 200
    return TypeAdapter(OpenCluster).validate_json(reply.content)


def found(client: TestClient, **body: str) -> ClusterMatch | None:
    reply = client.post("/graph/clusters/find", json=body)
    assert reply.status_code == 200
    return TypeAdapter(ClusterMatch | None).validate_json(reply.content)


def sizes(graph: Clusters) -> list[tuple[str | None, int]]:
    return [(group.name, group.count) for group in graph.groups]


def test_no_notes_gives_no_groups(me: TestClient) -> None:
    graph = everything(me)

    assert (graph.groups, graph.links, graph.next) == ((), (), None)
    assert (graph.total, graph.notes_total) == (0, 0)
    assert me.get("/graph/clusters/unlinked").status_code == 404


def test_notes_with_no_links(me: TestClient) -> None:
    written(me, "One")
    written(me, "Two")

    assert sizes(everything(me)) == [(None, 2)]
    inside = opened(me, "unlinked")
    assert {note.name for note in inside.notes} == {"One", "Two"}
    assert (inside.links, inside.outward, inside.next) == ((), (), None)


def test_two_worlds_are_never_in_one_group(me: TestClient) -> None:
    story = new_space(me, "story")
    assert separate(me, story).is_success
    king = character(me, story, "King")
    queen = character(me, story, "Queen")
    real = written(me, "Ashoka")
    other = written(me, "Kalinga")
    linked(me, king, queen)
    linked(me, real, other)
    # "Based on" is the one kind that leaves a world.
    linked(me, king, real)

    graph = everything(me)

    assert sorted((group.kind, group.count) for group in graph.groups) == [
        (ClusterKind.LINKED, 2),
        (ClusterKind.SEPARATE, 2),
    ]
    assert graph.links == ()
    inside = opened(me, story["id"])
    assert inside.group.name == story["name"]
    assert {note.name for note in inside.notes} == {"King", "Queen"}
    assert len(inside.links) == 1
    assert inside.outward == ()


def test_links_between_groups_are_counted(me: TestClient) -> None:
    left = [written(me, f"Left {number}") for number in range(4)]
    right = [written(me, f"Right {number}") for number in range(4)]
    for group in (left, right):
        for place, note in enumerate(group):
            for other in group[place + 1 :]:
                linked(me, note, other)
    linked(me, left[0], right[0])

    graph = everything(me)

    assert [group.count for group in graph.groups] == [4, 4]
    assert [(link.count, link.ai_only) for link in graph.links] == [(1, False)]
    first = next(g for g in graph.groups if (g.name or "").startswith("Left"))
    inside = opened(me, first.id)
    assert len(inside.notes) == 4
    assert len(inside.links) == 6
    assert [(one.note_id, one.count) for one in inside.outward] == [(UUID(left[0]), 1)]


def test_a_count_of_only_ai_links_says_so(me: TestClient, settings: Settings) -> None:
    left = [written(me, f"Left river {number}") for number in range(4)]
    right = [written(me, f"Right river {number}") for number in range(4)]
    for group in (left, right):
        for place, note in enumerate(group):
            for other in group[place + 1 :]:
                linked(me, note, other)
    relate(settings, left[0], right[0])

    graph = everything(me)

    assert [(link.count, link.ai_only) for link in graph.links] == [(1, True)]
    first = next(g for g in graph.groups if (g.name or "").startswith("Left"))
    assert [one.ai_only for one in opened(me, first.id).outward] == [True]


def test_a_day_only_opened_is_not_a_note(me: TestClient) -> None:
    assert me.put("/daily-pages/2027-01-01").is_success

    assert everything(me).groups == ()


def test_another_account_sees_none_of_it(me: TestClient, them: TestClient) -> None:
    story = new_space(me, "story")
    assert separate(me, story).is_success
    note = written(me, "Mine")
    linked(me, note, written(me, "Also mine"))
    character(me, story, "Secret")

    assert everything(them).groups == ()
    assert them.get(f"/graph/clusters/{note}").status_code == 404
    assert them.get(f"/graph/clusters/{story['id']}").status_code == 404
    assert found(them, name="Mine") is None


def test_a_deleted_note_is_gone(me: TestClient) -> None:
    kept, gone = written(me, "Kept"), written(me, "Gone")
    linked(me, kept, gone)

    assert me.delete(f"/notes/{gone}").status_code == 204

    assert sizes(everything(me)) == [(None, 1)]
    assert found(me, name="Gone") is None


def test_search_and_filters(me: TestClient, settings: Settings) -> None:
    river, heron = written(me, "The river"), written(me, "A heron")
    buried, weir = written(me, "A buried river"), written(me, "Weir")
    linked(me, river, heron)
    relate(settings, river, buried)
    bird = new_type(me, "Bird", heron)
    water = new_tag(me, "water", weir)

    assert sizes(everything(me, type=bird)) == [("The river", 1)]
    assert sizes(everything(me, tag=water)) == [(None, 1)]
    by_ai = everything(me, by="ai")
    assert [group.count for group in by_ai.groups] == [2]
    assert [link.origin for link in opened(me, by_ai.groups[0].id, by="ai").links] == [
        "ai"
    ]
    match = found(me, name="heron")
    assert match is not None
    assert match.note_id == UUID(heron)
    assert opened(me, match.group_id).notes[match.after].id == match.note_id
    assert found(me, name="heron", by="ai") is None
    assert found(me, name=str(uuid4())) is None
