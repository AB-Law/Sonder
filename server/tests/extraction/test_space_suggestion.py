"""Asking which space a note belongs to, through the API."""

import asyncio
from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import JsonValue
from sqlalchemy import text

from sonder.database.service import Database
from sonder.settings import Settings
from tests.notes.builders import new_note
from tests.spaces.test_spaces import new_space
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

SEA = "[1,0,0]"
SKY = "[0,1,0]"
ELSEWHERE = "[0,0,1]"


@pytest.fixture
def settings() -> Iterator[Settings]:
    with two_signed_in_accounts() as database:
        yield database


@pytest.fixture
def me(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, MINE)


@pytest.fixture
def them(settings: Settings) -> Iterator[TestClient]:
    yield from signed_in(settings, THEIRS)


def keep(settings: Settings, note_id: str, numbers: str, model: str = "m") -> None:
    """Keep numbers for the note's paragraphs, as the worker would."""
    query = text(
        "INSERT INTO passage_embedding "
        "(note_id, passage_id, owner_id, model, embedding) "
        "SELECT p.object_id, p.id, o.owner_id, :model, CAST(:numbers AS vector) "
        "FROM passage p JOIN object o ON o.id = p.object_id WHERE o.id = :note"
    )

    async def main() -> None:
        database = Database(settings.database_url)
        try:
            async with database.transaction() as session:
                values = {"model": model, "numbers": numbers, "note": note_id}
                await session.execute(query, values)
        finally:
            await database.close()

    asyncio.run(main())


def written(
    settings: Settings, client: TestClient, numbers: str, model: str = "m"
) -> str:
    new = new_note((uuid4(), "a scene"))
    assert client.post("/notes", json=new.model_dump(mode="json")).is_success
    keep(settings, str(new.note_id), numbers, model)
    return str(new.note_id)


def story(
    settings: Settings, client: TestClient, name: str, numbers: str
) -> dict[str, JsonValue]:
    space = new_space(client, "story", name)
    for _ in range(2):
        note = written(settings, client, numbers)
        assert client.put(f"/spaces/{space['id']}/notes/{note}").is_success
    return space


def suggested(client: TestClient, note: str) -> str | None:
    space = client.get(f"/notes/{note}/space-suggestion").json()["space"]
    return None if space is None else space["name"]


def test_it_names_the_closest_space_and_moves_nothing(
    settings: Settings, me: TestClient
) -> None:
    story(settings, me, "The Sea", SEA)
    story(settings, me, "The Sky", SKY)
    note = written(settings, me, SKY)

    assert suggested(me, note) == "The Sky"
    assert me.get(f"/notes/{note}/spaces").json() == []


def test_stor_4_a_scene_with_no_clear_story_is_not_sure(
    settings: Settings, me: TestClient
) -> None:
    story(settings, me, "The Sea", SEA)
    note = written(settings, me, ELSEWHERE)

    assert suggested(me, note) is None


def test_none_without_numbers_or_when_already_in_a_space(
    settings: Settings, me: TestClient
) -> None:
    sea = story(settings, me, "The Sea", SEA)
    new = new_note((uuid4(), "not read yet"))
    assert me.post("/notes", json=new.model_dump(mode="json")).is_success
    filed = written(settings, me, SEA)
    assert me.put(f"/spaces/{sea['id']}/notes/{filed}").is_success

    assert suggested(me, str(new.note_id)) is None
    assert suggested(me, filed) is None


def test_numbers_from_another_model_are_not_compared(
    settings: Settings, me: TestClient
) -> None:
    story(settings, me, "The Sea", SEA)

    assert suggested(me, written(settings, me, SEA, "other")) is None


def test_a_note_marked_no_ai_is_not_compared(
    settings: Settings, me: TestClient
) -> None:
    story(settings, me, "The Sea", SEA)
    note = written(settings, me, SEA)
    # The numbers are still there, as before the worker gets to them.
    assert me.put(f"/notes/{note}/privacy", json={"setting": "no_ai"}).is_success

    assert suggested(me, note) is None


def test_another_account_sees_neither_the_note_nor_the_spaces(
    settings: Settings, me: TestClient, them: TestClient
) -> None:
    story(settings, me, "The Sea", SEA)
    mine = written(settings, me, SEA)
    theirs = written(settings, them, SEA)

    assert them.get(f"/notes/{mine}/space-suggestion").status_code == 404
    assert suggested(them, theirs) is None


def dismiss(client: TestClient, note: str, space: dict[str, JsonValue]) -> int:
    path = f"/notes/{note}/space-suggestion/{space['id']}/dismissed"
    return client.put(path).status_code


def test_a_dismissed_suggestion_does_not_return(
    settings: Settings, me: TestClient
) -> None:
    sea = story(settings, me, "The Sea", SEA)
    note = written(settings, me, SEA)
    other = written(settings, me, SEA)

    assert dismiss(me, note, sea) == 204
    assert dismiss(me, note, sea) == 204

    assert suggested(me, note) is None
    assert suggested(me, other) == "The Sea"
    assert me.delete(f"/notes/{note}").is_success


def test_another_account_cannot_dismiss(
    settings: Settings, me: TestClient, them: TestClient
) -> None:
    sea = story(settings, me, "The Sea", SEA)
    mine = written(settings, me, SEA)
    theirs = written(settings, them, SEA)

    assert dismiss(them, mine, sea) == 404
    assert dismiss(them, theirs, sea) == 404
    assert suggested(me, mine) == "The Sea"
