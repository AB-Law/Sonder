"""GR-1: the notes near a note, through the web API on a real database."""

import asyncio
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import PostgresDsn, TypeAdapter
from sqlalchemy import text

from sonder.accounts.service import AccountId
from sonder.database.service import Database, sqlalchemy_url
from sonder.graph.near_service import NearGraph
from sonder.graph.related_service import NewRelated, Quoted, RelatedNotes
from sonder.settings import Settings
from tests.spaces.test_spaces import new_space, written
from tests.spaces.test_world_links import mention
from tests.spaces.test_worlds import character, me, settings, them

pytestmark = pytest.mark.integration

__all__ = ["me", "settings", "them"]


def near(client: TestClient, note: str) -> NearGraph:
    reply = client.get(f"/notes/{note}/near")
    assert reply.status_code == 200
    return TypeAdapter(NearGraph).validate_json(reply.content)


def names(graph: NearGraph) -> list[str]:
    return [note.name for note in graph.notes]


def linked(client: TestClient, source: str, target: str) -> str:
    reply = mention(client, source, target)
    assert reply.status_code == 201
    return str(reply.json()["id"])


def test_links_both_ways_up_to_two_steps(me: TestClient) -> None:
    centre, into, out, two, three = (
        written(me, words) for words in ("Centre", "Into", "Out", "Two", "Three")
    )
    linked(me, into, centre)
    first = linked(me, centre, out)
    linked(me, out, two)
    linked(me, two, three)

    graph = near(me, centre)

    assert names(graph)[0] == "Centre"
    assert {note.name: note.steps for note in graph.notes} == {
        "Centre": 0,
        "Into": 1,
        "Out": 1,
        "Two": 2,
    }
    assert (graph.total, graph.next) == (3, None)
    assert len(graph.links) == 3
    [made] = [link for link in graph.links if link.id == UUID(first)]
    assert (made.kind, made.origin, made.passage_id) == ("relates_to", "you", None)


def test_each_note_has_its_type_and_tags(me: TestClient) -> None:
    note = written(me, "Tagged")
    tag = {"id": "7b0f2c1a-0000-4000-8000-000000000001", "name": "water"}
    assert me.post("/tags", json=tag).status_code == 201
    assert me.put(f"/tags/{tag['id']}/notes/{note}").status_code == 204

    [only] = near(me, note).notes

    assert (only.type_name, only.tags) == (None, ("water",))


def test_grph_3_nothing_from_another_story_appears(me: TestClient) -> None:
    leader = written(me, "Ashoka")
    story_a, story_b = new_space(me, "story"), new_space(me, "story")
    king = character(me, story_a, "King A")
    other = character(me, story_b, "King B")
    linked(me, king, leader)
    linked(me, other, leader)

    graph = near(me, king)

    assert names(graph) == ["King A", "Ashoka"]
    assert len(graph.links) == 1
    assert graph.total == 1


def test_a_deleted_note_is_gone_with_what_was_behind_it(me: TestClient) -> None:
    centre, middle, far = (written(me, words) for words in ("A", "B", "C"))
    linked(me, centre, middle)
    linked(me, middle, far)

    assert me.delete(f"/notes/{middle}").status_code == 204
    graph = near(me, centre)

    assert (names(graph), graph.links, graph.total) == (["A"], (), 0)
    assert me.get(f"/notes/{middle}/near").status_code == 404


def test_another_account_cannot_read_it(me: TestClient, them: TestClient) -> None:
    centre, other = written(me, "Mine"), written(me, "Also mine")
    linked(me, centre, other)

    assert them.get(f"/notes/{centre}/near").status_code == 404
    assert names(near(them, written(them, "Theirs"))) == ["Theirs"]


def _relate(settings: Settings, here: str, there: str) -> None:
    """Stands in for AI having compared the two notes."""

    async def store() -> None:
        url = sqlalchemy_url(settings.database_url).set(drivername="postgresql")
        database = Database(PostgresDsn(url.render_as_string(hide_password=False)))
        query = "SELECT id FROM passage WHERE object_id = :note"
        async with database.transaction() as session:
            ends = [
                (await session.execute(text(query), {"note": note})).scalar_one()
                for note in (here, there)
            ]
            new = NewRelated(
                to_note_id=UUID(there),
                reason="Both are about rivers.",
                here=Quoted(passage_id=ends[0], quote="river"),
                there=Quoted(passage_id=ends[1], quote="river"),
            )
            await RelatedNotes(database).store_in(
                session, AccountId(1), UUID(here), (new,), frozenset()
            )
        await database.close()

    asyncio.run(store())


def test_your_links_go_first_and_a_rejected_ai_link_is_gone(
    me: TestClient, settings: Settings
) -> None:
    centre = written(me, "The river")
    by_ai = written(me, "A buried river")
    by_you = written(me, "Yours")
    _relate(settings, centre, by_ai)
    linked(me, centre, by_you)

    graph = near(me, centre)
    [ai] = [link for link in graph.links if link.origin == "ai"]
    assert names(graph) == ["The river", "Yours", "A buried river"]
    assert ai.passage_text == "The river"

    assert me.delete(f"/links/{ai.id}").status_code == 204

    assert names(near(me, centre)) == ["The river", "Yours"]
