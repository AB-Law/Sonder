"""A space set up the writer's own way: its kinds, and what it is about."""

import asyncio
from collections.abc import Iterator
from io import BytesIO
from uuid import UUID, uuid4
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, JsonValue

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AiGateway, AiRequest, Place, StandInProvider
from sonder.database.service import Database
from sonder.notes.service import Notes
from sonder.settings import Settings
from sonder.spaces.about_service import SpaceAbout
from tests.spaces.test_spaces import block_names, type_names, written
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

ABOUT = "A mystery set in a flooded harbour town."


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


def set_up(client: TestClient, **extra: JsonValue) -> dict[str, JsonValue]:
    sent = {"id": str(uuid4()), "name": "Salt", "template": "blank", **extra}
    reply = client.post("/spaces", json=sent)
    assert reply.status_code == 201
    return reply.json()


def test_a_space_takes_the_writers_own_kinds_and_switches(me: TestClient) -> None:
    space = set_up(
        me,
        description=f"  {ABOUT} ",
        kinds=["Clue", "Character", "Clue"],
        switches={"status": False, "timeline": True},
    )

    assert space["description"] == ABOUT
    assert space["switches"] == {"status": False, "timeline": True}
    assert block_names(me, space) == ["Clue", "Character"]
    assert type_names(me) == ["Character", "Clue"]


def test_the_description_can_be_changed_and_is_exported(me: TestClient) -> None:
    space = set_up(me, description=ABOUT)
    path = f"/spaces/{space['id']}/description"

    changed = me.put(path, json={"description": "A sequel."})

    assert changed.json()["description"] == "A sequel."
    with ZipFile(BytesIO(me.get("/export/json").content)) as zipped:
        exported = b"".join(zipped.read(name) for name in zipped.namelist())
    assert b"A sequel." in exported


def test_another_account_cannot_read_or_change_it(
    me: TestClient, them: TestClient
) -> None:
    space = set_up(me, description=ABOUT)
    path = f"/spaces/{space['id']}/description"

    assert them.put(path, json={"description": "Mine now"}).status_code == 404
    assert them.get(f"/spaces/{space['id']}").status_code == 404
    assert me.get(f"/spaces/{space['id']}").json()["description"] == ABOUT


class _Names(BaseModel):
    names: list[str]


def test_a_model_is_told_what_a_notes_space_is_about(
    me: TestClient, settings: Settings
) -> None:
    space = set_up(me, description=ABOUT)
    inside = written(me, "Mira rows out.")
    outside = written(me, "Buy milk.")
    assert me.put(f"/spaces/{space['id']}/notes/{inside}").is_success
    cloud = StandInProvider("cloud", '{"names": []}')

    async def ask() -> None:
        database = Database(settings.database_url)
        about = SpaceAbout(database)
        gateway = AiGateway(database, {Place.CLOUD: cloud}, background=about.of_notes)
        try:
            for note_id in (UUID(inside), UUID(outside)):
                note = await Notes(database).latest(AccountId(1), note_id)
                passages = tuple((note_id, p.id) for p in note.paragraphs)
                request = AiRequest(task="find_people", passages=passages)
                await gateway.ask(AccountId(1), request, _Names)
            assert await about.of_notes(AccountId(2), [UUID(inside)]) == ()
        finally:
            await database.close()

    asyncio.run(ask())

    told, untold = cloud.received
    assert told.about == (f"Salt: {ABOUT}",)
    assert ABOUT in told.message()
    assert "never quote it" in told.notice()
    assert (untold.about, untold.message()) == ((), '["Buy milk."]')
