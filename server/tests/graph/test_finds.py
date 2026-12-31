"""GR-9: what AI found with no note, through the web API on a real database."""

import asyncio
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import PostgresDsn, TypeAdapter
from sqlalchemy import text

from sonder.accounts.service import AccountId
from sonder.database.service import Database, sqlalchemy_url
from sonder.graph.finds_service import MOST_DOTS, Finds
from sonder.graph.service import Findings, FoundKind, NewMention, NoteFindings
from sonder.settings import Settings
from tests.spaces.test_spaces import new_space, written
from tests.spaces.test_worlds import character, me, run, separate, settings, them

pytestmark = pytest.mark.integration

__all__ = ["me", "settings", "them"]


def found_in(
    settings: Settings, note: str, *names: str, matched: UUID | None = None
) -> None:
    """Stands in for AI having read the note, finding these people."""

    async def store() -> None:
        url = sqlalchemy_url(settings.database_url).set(drivername="postgresql")
        database = Database(PostgresDsn(url.render_as_string(hide_password=False)))
        query = "SELECT id FROM passage WHERE object_id = :note"
        async with database.transaction() as session:
            passage = (await session.execute(text(query), {"note": note})).scalar_one()
        mentions = tuple(
            NewMention(
                kind=FoundKind.PERSON,
                name=name,
                passage_id=passage,
                quote=name,
                entity_id=matched,
            )
            for name in names
        )
        findings = NoteFindings(note_id=UUID(note), mentions=mentions)
        await Findings(database).store(AccountId(1), findings)
        await database.close()

    asyncio.run(store())


def finds(client: TestClient, *notes: str, others: int = 0) -> Finds:
    sent = {"note_ids": list(notes), "other_dots": others}
    reply = client.post("/graph/finds", json=sent)
    assert reply.status_code == 200
    return TypeAdapter(Finds).validate_json(reply.content)


def names(found: Finds) -> list[str]:
    return [one.name for one in found.items]


def test_one_find_joins_each_drawn_note_that_mentions_it(
    me: TestClient, settings: Settings
) -> None:
    first = written(me, "Ada and Ben walk")
    second = written(me, "Ada swims")
    found_in(settings, first, "Ada", "Ben")
    (ada,) = [one for one in finds(me, first).items if one.name == "Ada"]
    found_in(settings, second, "Ada", matched=ada.entity_id)

    both = finds(me, first, second)

    assert names(both) == ["Ada", "Ben"]
    assert {j.passage_text for j in both.items[0].joins} == {
        "Ada and Ben walk",
        "Ada swims",
    }
    assert names(finds(me, second)) == ["Ada"]


def test_grph_8_nothing_from_another_world_is_shown(
    me: TestClient, settings: Settings
) -> None:
    story = new_space(me, "story")
    assert separate(me, story).is_success
    king = character(me, story, "The king meets Ada")
    real = written(me, "Ashoka meets Ben")
    found_in(settings, king, "Ada")
    found_in(settings, real, "Ben")

    assert names(finds(me, king, real)) == ["Ada"]
    assert names(finds(me, real, king)) == ["Ben"]


def test_grph_8_a_rejected_find_is_gone_until_the_rejection_is_undone(
    me: TestClient, settings: Settings
) -> None:
    note = written(me, "Ada walks")
    found_in(settings, note, "Ada")
    listed = me.get(f"/notes/{note}/found").json()["items"][0]
    place = listed["places"][0]

    assert me.delete(f"/found/mentions/{place['mention_id']}").is_success
    # Reading the note again does not bring it back.
    found_in(settings, note, "Ada")
    assert finds(me, note).total == 0

    removed = {
        "entity_id": listed["entity_id"],
        "kind": listed["kind"],
        "name": listed["name"],
        "places": [{"passage_id": place["passage_id"], "quote": place["quote"]}],
    }
    assert me.post(f"/notes/{note}/found/items", json=removed).is_success
    assert names(finds(me, note)) == ["Ada"]


def test_a_name_that_has_a_note_is_not_a_find(
    me: TestClient, settings: Settings
) -> None:
    note = written(me, "Ada and Ben walk")
    found_in(settings, note, "Ada", "Ben")
    written(me, "ada")

    assert names(finds(me, note)) == ["Ben"]


def test_finds_get_only_the_room_the_other_dots_leave(
    me: TestClient, settings: Settings
) -> None:
    note = written(me, "Ada and Ben walk")
    found_in(settings, note, "Ada", "Ben")

    tight = finds(me, note, others=MOST_DOTS - 2)

    assert (len(tight.items), tight.total) == (1, 2)


def test_a_deleted_note_and_edited_words_take_their_finds_away(
    me: TestClient, settings: Settings
) -> None:
    gone, edited = written(me, "Ada walks"), written(me, "Ben swims")
    found_in(settings, gone, "Ada")
    found_in(settings, edited, "Ben")
    run(settings, "UPDATE passage SET text = 'Nobody' WHERE object_id = :n", n=edited)

    assert me.delete(f"/notes/{gone}").is_success

    assert finds(me, gone, edited).total == 0
    assert finds(me, edited).total == 0


def test_another_account_sees_none_of_them(
    me: TestClient, them: TestClient, settings: Settings
) -> None:
    note = written(me, "Ada walks")
    found_in(settings, note, "Ada")

    assert finds(them, note).total == 0
    assert finds(them, str(uuid4())).total == 0
