"""Separate worlds through the running app, and by direct database writes."""

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from pydantic import JsonValue
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from sonder.database.service import sqlalchemy_url
from sonder.settings import Settings
from tests.spaces.test_spaces import new_space, written
from tests.two_accounts import MINE, THEIRS, signed_in, two_signed_in_accounts

pytestmark = pytest.mark.integration

MAIN = "00000000-0000-0000-0000-000000000000"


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


def add(client: TestClient, space: dict[str, JsonValue], note: str) -> Response:
    return client.put(f"/spaces/{space['id']}/notes/{note}")


def separate(client: TestClient, space: dict[str, JsonValue]) -> Response:
    return client.put(f"/spaces/{space['id']}/separate")


def link(
    client: TestClient, source: str, target: str, kind: str = "relates_to"
) -> Response:
    sent = {
        "link_id": str(uuid4()),
        "from_note_id": source,
        "to_note_id": target,
        "kind": kind,
    }
    return client.post("/links", json=sent)


def character(client: TestClient, space: dict[str, JsonValue], name: str) -> str:
    note = written(client, name)
    assert add(client, space, note).status_code == 204
    return note


def shared(reply: Response) -> dict[str, list[str]]:
    assert reply.status_code == 409
    return {note["name"]: note["reasons"] for note in reply.json()["shared"]}


def run(settings: Settings, statement: str, **values: object) -> list[str]:
    """Write to the database directly, past every check in the app."""
    engine = create_engine(sqlalchemy_url(settings.database_url))
    try:
        with engine.begin() as connection:
            result = connection.execute(text(statement), values)
            if not result.returns_rows:
                return []
            return [str(value) for value in result.scalars()]
    finally:
        engine.dispose()


def world(settings: Settings, note: str) -> str:
    return run(settings, "SELECT world_id FROM object WHERE id = :id", id=note)[0]


@pytest.mark.parametrize(
    ("template", "kept"), [("story", True), ("research", False), ("blank", False)]
)
def test_only_a_story_keeps_separate_by_default(
    me: TestClient, template: str, kept: bool
) -> None:
    assert new_space(me, template)["kept_separate"] is kept


def test_the_template_default_can_be_overruled(me: TestClient) -> None:
    sent = {"id": str(uuid4()), "name": "Open", "template": "story"}

    reply = me.post("/spaces", json={**sent, "keep_separate": False})

    assert reply.json()["kept_separate"] is False


def test_stor_1_the_same_name_in_two_stories_is_two_characters(
    me: TestClient, settings: Settings
) -> None:
    first, second = new_space(me, "story", "A"), new_space(me, "story", "B")
    maya, other_maya = character(me, first, "Maya"), character(me, second, "Maya")

    assert (world(settings, maya), world(settings, other_maya)) == (
        first["id"],
        second["id"],
    )
    assert link(me, maya, other_maya).status_code == 409
    assert add(me, second, maya).status_code == 409


def test_only_a_based_on_link_joins_two_worlds(me: TestClient) -> None:
    real = written(me, "A real leader")
    invented = character(me, new_space(me, "story"), "Leader")

    assert link(me, invented, real).status_code == 409
    made = link(me, invented, real, "based_on")
    assert made.status_code == 201
    renamed = me.patch(f"/links/{made.json()['id']}", json={"kind": "relates_to"})
    assert renamed.status_code == 409


def test_spce_1_a_space_that_is_not_separate_links_to_the_real_person(
    me: TestClient,
) -> None:
    real = written(me, "Ada")
    finding = character(me, new_space(me, "research"), "Finding")

    assert link(me, finding, real).status_code == 201


def test_spce_2_shared_notes_are_listed_and_nothing_changes(
    me: TestClient, settings: Settings
) -> None:
    study, other = new_space(me, "research"), new_space(me)
    both = character(me, study, "In two spaces")
    assert add(me, other, both).is_success
    linked = character(me, study, "Linked outside")
    assert link(me, written(me, "Real life"), linked).is_success
    today = me.put("/daily-pages/2026-12-28").json()["note"]["version"]["note_id"]
    assert add(me, study, today).is_success
    alone = character(me, study, "Alone")

    listed = shared(separate(me, study))

    assert listed == {
        "In two spaces": ["other_space"],
        "Linked outside": ["linked"],
        "": ["journal"],
    }
    assert me.get(f"/spaces/{study['id']}").json()["kept_separate"] is False
    assert world(settings, alone) == MAIN


def test_once_split_the_space_takes_its_notes_to_its_own_world(
    me: TestClient, settings: Settings
) -> None:
    study = new_space(me, "research")
    first, second = character(me, study, "One"), character(me, study, "Two")
    assert link(me, first, second).is_success

    assert separate(me, study).json()["kept_separate"] is True
    assert separate(me, study).status_code == 200

    assert {world(settings, first), world(settings, second)} == {str(study["id"])}


@pytest.mark.parametrize("target_is_story_note", [True, False])
def test_a_shared_note_cannot_join_a_separate_space(
    me: TestClient, target_is_story_note: bool
) -> None:
    story = new_space(me, "story")
    note, real = written(me, "Friend"), written(me, "Real")
    ends = (real, note) if target_is_story_note else (note, real)
    assert link(me, *ends).is_success

    assert shared(add(me, story, note)) == {"Friend": ["linked"]}


def test_a_link_to_a_deleted_note_shares_nothing(me: TestClient) -> None:
    note, gone = written(me), written(me)
    assert link(me, note, gone).is_success
    assert me.delete(f"/notes/{gone}").is_success

    assert add(me, new_space(me, "story"), note).status_code == 204


def test_a_note_leaves_a_separate_space_only_when_unlinked(
    me: TestClient, settings: Settings
) -> None:
    story = new_space(me, "story")
    first, second = character(me, story, "One"), character(me, story, "Two")
    made = link(me, first, second).json()
    path = f"/spaces/{story['id']}/notes/{first}"

    assert me.delete(path).status_code == 409
    assert me.delete(f"/links/{made['id']}").is_success
    assert me.delete(path).status_code == 204
    assert world(settings, first) == MAIN


def test_a_separate_space_is_removed_only_when_empty(me: TestClient) -> None:
    story = new_space(me, "story")
    note = character(me, story, "Maya")

    assert me.delete(f"/spaces/{story['id']}").status_code == 409
    assert me.delete(f"/spaces/{story['id']}/notes/{note}").is_success
    assert me.delete(f"/spaces/{story['id']}").status_code == 204


def test_another_account_cannot_separate_my_space(
    me: TestClient, them: TestClient
) -> None:
    study = new_space(me, "research")

    assert separate(them, study).status_code == 404
    assert me.get(f"/spaces/{study['id']}").json()["kept_separate"] is False


def test_stor_2_the_database_refuses_to_join_worlds(
    me: TestClient, settings: Settings
) -> None:
    story, research = new_space(me, "story"), new_space(me, "research")
    invented = character(me, story, "Maya")
    real, found = written(me, "Maya"), character(me, research, "Finding")
    assert link(me, real, found).is_success
    forced = [
        # A link across worlds.
        (
            "INSERT INTO link (id, owner_id, from_id, to_id, kind, origin,"
            " review_state) VALUES (gen_random_uuid(), 1, :real, :invented,"
            " 'relates_to', 'you', 'accepted')"
        ),
        # A note moved away from the note it is linked to, or from its space.
        "UPDATE object SET world_id = :story WHERE id = :real",
        "UPDATE object SET world_id = :main WHERE id = :invented",
        # A note put in a space of another world.
        (
            "INSERT INTO space_member (space_id, object_id, owner_id)"
            " VALUES (:research, :invented, 1)"
        ),
        "UPDATE space SET kept_separate = false WHERE id = :story",
        "UPDATE space SET kept_separate = true WHERE id = :research",
        "DELETE FROM space WHERE id = :story",
    ]
    values = {
        "real": real,
        "invented": invented,
        "story": story["id"],
        "research": research["id"],
        "main": MAIN,
    }

    for statement in forced:
        with pytest.raises(IntegrityError):
            run(settings, statement, **values)


def test_a_change_made_at_the_same_moment_is_still_refused(
    me: TestClient, settings: Settings
) -> None:
    first, second = written(me), written(me)
    engine = create_engine(sqlalchemy_url(settings.database_url))
    with engine.connect() as mover, engine.connect() as linker:
        moving = mover.begin()
        mover.execute(
            text("UPDATE object SET world_id = gen_random_uuid() WHERE id = :id"),
            {"id": second},
        )
        linking = linker.begin()
        linker.execute(
            text(
                "INSERT INTO link (id, owner_id, from_id, to_id, kind, origin,"
                " review_state) VALUES (gen_random_uuid(), 1, :first, :second,"
                " 'relates_to', 'you', 'accepted')"
            ),
            {"first": first, "second": second},
        )
        with ThreadPoolExecutor(max_workers=1) as pool:
            commit = pool.submit(linking.commit)
            with pytest.raises(TimeoutError):
                commit.result(timeout=1)
            moving.commit()
            with pytest.raises(IntegrityError):
                commit.result(timeout=10)
    engine.dispose()
