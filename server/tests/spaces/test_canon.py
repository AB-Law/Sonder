"""Which notes are canon together (STOR-5), with two accounts."""

import asyncio
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.settings import Settings
from sonder.spaces.canon_service import CanonNotes
from tests.spaces.test_overview import add_note, arrange, new_space, type_id
from tests.spaces.test_statuses import mark, me, settings, switch

pytestmark = pytest.mark.integration

__all__ = ["me", "settings"]

# The accounts of tests.two_accounts.
MY_ID, THEIR_ID = AccountId(1), AccountId(2)


def beside(settings: Settings, owner: AccountId, note: str) -> set[str]:

    async def ask() -> dict[UUID, tuple[UUID, ...]]:
        database = Database(settings.database_url)
        try:
            return await CanonNotes(database).beside(owner, UUID(note))
        finally:
            await database.close()

    return {str(found) for found in asyncio.run(ask())}


def story(client: TestClient, *names: str) -> tuple[str, list[str]]:
    space = new_space(client, "research")
    notes = [add_note(client, space, "Claim", name) for name in names]
    assert arrange(client, space, type_id(client, "Claim")) == 200
    switch(client, space, labels=True)
    return space, notes


def test_only_two_canon_notes_of_one_space_are_together(
    me: TestClient, settings: Settings
) -> None:
    space, (first, second, _draft) = story(me, "One", "Two", "Three")
    assert beside(settings, MY_ID, first) == set()

    assert mark(me, space, first, "canon") == 204
    assert beside(settings, MY_ID, first) == set()

    assert mark(me, space, second, "canon") == 204
    assert beside(settings, MY_ID, first) == {second}
    assert beside(settings, MY_ID, second) == {first}

    assert mark(me, space, second, "discarded") == 204
    assert beside(settings, MY_ID, first) == set()


def test_labels_off_means_nothing_is_canon(me: TestClient, settings: Settings) -> None:
    space, (first, second) = story(me, "One", "Two")
    assert mark(me, space, first, "canon") == 204
    assert mark(me, space, second, "canon") == 204

    switch(me, space, labels=False)

    assert beside(settings, MY_ID, first) == set()


def test_another_account_sees_none_of_them(me: TestClient, settings: Settings) -> None:
    space, (first, second) = story(me, "One", "Two")
    assert mark(me, space, first, "canon") == 204
    assert mark(me, space, second, "canon") == 204

    assert beside(settings, THEIR_ID, first) == set()
