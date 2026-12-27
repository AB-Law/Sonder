"""Tags and collections on a real database, with two accounts."""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import uuid4

import pytest

from sonder.database.service import Database
from sonder.notes.service import (
    Group,
    GroupedNote,
    GroupExistsError,
    GroupKind,
    GroupNotFoundError,
    NewGroup,
    NoteGroups,
    NoteNotFoundError,
    Notes,
)
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER
from tests.notes.builders import new_note

pytestmark = pytest.mark.integration

Work = Callable[[Notes, NoteGroups, NoteGroups], Awaitable[None]]
Run = Callable[[Work], None]


@pytest.fixture
def run(two_accounts: Settings) -> Run:
    def with_groups(work: Work) -> None:
        async def main() -> None:
            database = Database(two_accounts.database_url)
            try:
                await work(
                    Notes(database),
                    NoteGroups(database, GroupKind.TAG),
                    NoteGroups(database, GroupKind.COLLECTION),
                )
            finally:
                await database.close()

        asyncio.run(main())

    return with_groups


def group(name: str = "Work") -> NewGroup:
    # A name of its own, as the tests share a database.
    return NewGroup(id=uuid4(), name=f"{name} {uuid4()}")


def test_notes_are_listed_in_a_group_and_groups_on_a_note(run: Run) -> None:
    first, second = new_note((uuid4(), "First")), new_note()
    new = group()

    async def work(notes: Notes, tags: NoteGroups, _collections: NoteGroups) -> None:
        for note in (first, second):
            await notes.create(OWNER, note)
        created = await tags.create(OWNER, new)
        for note in (first, second, first):
            await tags.add_note(OWNER, new.id, note.note_id)

        assert await tags.create(OWNER, new) == created
        assert created in await tags.all(OWNER)
        assert await tags.notes(OWNER, new.id) == [
            GroupedNote(id=first.note_id, name="First"),
            GroupedNote(id=second.note_id, name=""),
        ]
        assert await tags.of_note(OWNER, first.note_id) == [created]

    run(work)


@pytest.mark.parametrize("kind", list(GroupKind))
def test_removing_a_tag_or_collection_never_removes_a_note(
    run: Run, kind: GroupKind
) -> None:
    note = new_note((uuid4(), "Keep me"))
    new = group()

    async def work(notes: Notes, tags: NoteGroups, collections: NoteGroups) -> None:
        groups = tags if kind is GroupKind.TAG else collections
        stored = await notes.create(OWNER, note)
        await groups.create(OWNER, new)

        await groups.add_note(OWNER, new.id, note.note_id)
        await groups.remove_note(OWNER, new.id, note.note_id)
        await groups.remove_note(OWNER, new.id, note.note_id)
        assert await groups.notes(OWNER, new.id) == []

        await groups.add_note(OWNER, new.id, note.note_id)
        await groups.remove(OWNER, new.id)
        assert await groups.of_note(OWNER, note.note_id) == []
        assert (await notes.latest(OWNER, note.note_id)).version == stored

    run(work)


def test_a_name_is_taken_whatever_its_capitals(run: Run) -> None:
    new = group()
    shouted = NewGroup(id=uuid4(), name=new.name.upper())

    async def work(_notes: Notes, tags: NoteGroups, collections: NoteGroups) -> None:
        await tags.create(OWNER, new)

        with pytest.raises(GroupExistsError):
            await tags.create(OWNER, shouted)
        with pytest.raises(GroupExistsError):
            await tags.create(OWNER, NewGroup(id=new.id, name="Another"))
        # A collection may share a tag's name.
        assert await collections.create(OWNER, shouted)

    run(work)


def test_a_tag_is_not_a_collection(run: Run) -> None:
    new = group()

    async def work(_notes: Notes, tags: NoteGroups, collections: NoteGroups) -> None:
        await tags.create(OWNER, new)

        with pytest.raises(GroupNotFoundError):
            await collections.notes(OWNER, new.id)
        with pytest.raises(GroupNotFoundError):
            await collections.remove(OWNER, new.id)

    run(work)


def test_another_account_cannot_read_or_change_a_group(run: Run) -> None:
    mine, theirs = new_note(), new_note()
    new, other = group(), group()

    async def work(notes: Notes, tags: NoteGroups, _collections: NoteGroups) -> None:
        await notes.create(OWNER, mine)
        await notes.create(OTHER, theirs)
        created: Group = await tags.create(OWNER, new)
        await tags.create(OTHER, other)
        await tags.add_note(OWNER, new.id, mine.note_id)

        assert created not in await tags.all(OTHER)
        with pytest.raises(GroupNotFoundError):
            await tags.notes(OTHER, new.id)
        with pytest.raises(GroupNotFoundError):
            await tags.add_note(OTHER, new.id, theirs.note_id)
        with pytest.raises(GroupNotFoundError):
            await tags.remove_note(OTHER, new.id, mine.note_id)
        with pytest.raises(GroupNotFoundError):
            await tags.remove(OTHER, new.id)
        with pytest.raises(GroupExistsError):
            await tags.create(OTHER, new)
        with pytest.raises(NoteNotFoundError):
            await tags.add_note(OTHER, other.id, mine.note_id)
        with pytest.raises(NoteNotFoundError):
            await tags.of_note(OTHER, mine.note_id)
        assert [note.id for note in await tags.notes(OWNER, new.id)] == [mine.note_id]

    run(work)
