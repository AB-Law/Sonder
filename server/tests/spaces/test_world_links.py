"""What can be linked from a note, how, and what search says, across worlds."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from pydantic import JsonValue

from tests.spaces.test_spaces import new_space, written
from tests.spaces.test_worlds import add, character, me, settings, them

pytestmark = pytest.mark.integration

__all__ = ["me", "settings", "them"]


def choices(client: TestClient, source: str, name: str) -> dict[str, JsonValue]:
    sent = {"name": name, "from_note_id": source}
    reply = client.post("/notes/find-by-name", json=sent)
    assert reply.status_code == 200
    return reply.json()


def ids(listed: JsonValue) -> set[str]:
    assert isinstance(listed, list)
    return {str(note["id"]) for note in listed if isinstance(note, dict)}


def mention(client: TestClient, source: str, target: str) -> Response:
    """A link as the @ picker makes one, with no kind."""
    sent = {"link_id": str(uuid4()), "from_note_id": source, "to_note_id": target}
    return client.post("/links", json=sent)


def test_same_names_in_two_stories_are_not_offered_to_each_other(
    me: TestClient,
) -> None:
    """STOR-1."""
    first, second = new_space(me, "story"), new_space(me, "story")
    maya_a = character(me, first, "Maya")
    maya_b = character(me, second, "Maya")
    scene = character(me, second, "Scene")

    found = choices(me, scene, "Maya")

    assert ids(found["notes"]) == {maya_b}
    assert ids(found["real_life"]) == set()
    assert found["world_id"] == second["id"]
    assert mention(me, scene, maya_a).status_code == 409


def test_real_life_does_not_see_into_a_story(me: TestClient) -> None:
    story = new_space(me, "story")
    character(me, story, "Maya")
    real = written(me, "Maya")

    found = choices(me, written(me, "Diary"), "Maya")

    assert ids(found["notes"]) == {real}
    assert found["world_id"] is None


def test_a_shared_research_space_links_to_the_same_person(me: TestClient) -> None:
    """SPCE-1."""
    research = new_space(me, "research")
    source = character(me, research, "Findings")
    person = written(me, "Ada")

    assert ids(choices(me, source, "Ada")["notes"]) == {person}
    reply = mention(me, source, person)

    assert reply.status_code == 201
    assert reply.json()["kind"] == "relates_to"


def test_a_story_links_to_a_real_person_as_based_on(me: TestClient) -> None:
    """STOR-3: a separate character, with a "based on" link."""
    leader = written(me, "Ashoka")
    story = new_space(me, "story")
    king = character(me, story, "Ashoka")

    found = choices(me, king, "Ashoka")
    assert ids(found["notes"]) == {king}
    assert ids(found["real_life"]) == {leader}

    reply = mention(me, king, leader)
    assert reply.status_code == 201
    assert reply.json()["kind"] == "based_on"


def test_no_name_offers_nothing_from_real_life(me: TestClient) -> None:
    written(me, "Ada")
    story = new_space(me, "story")

    found = choices(me, character(me, story, "Scene"), "")

    assert ids(found["real_life"]) == set()


def test_another_account_learns_nothing_of_a_notes_world(
    me: TestClient, them: TestClient
) -> None:
    story = new_space(me, "story")
    scene = character(me, story, "Scene")
    theirs = written(them, "Maya")

    found = choices(them, scene, "Maya")

    assert ids(found["notes"]) == {theirs}
    assert found["world_id"] is None


def test_search_names_each_results_spaces(me: TestClient, them: TestClient) -> None:
    story = new_space(me, "story")
    inside = character(me, story, "Lighthouse keeper")
    outside = written(me, "Lighthouse visit")
    research = new_space(me, "research")
    assert add(me, research, outside).status_code == 204

    found = me.post("/search", json={"words": "lighthouse"}).json()["notes"]

    spaces = {note["note_id"]: note["spaces"] for note in found}
    assert spaces == {inside: [story["name"]], outside: [research["name"]]}
    assert them.post("/search", json={"words": "lighthouse"}).json()["notes"] == []
