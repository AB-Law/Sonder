"""The list of notes on a real database."""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import date
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine, text

from sonder.accounts.service import AccountId
from sonder.database.service import Database, sqlalchemy_url
from sonder.notes.service import (
    DailyPages,
    GroupKind,
    Inbox,
    InvalidCursorError,
    ListOrder,
    ListQuery,
    NewGroup,
    NewNoteType,
    NoteGroups,
    NoteList,
    Notes,
    NoteTypes,
    Version,
)
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER
from tests.notes.builders import change, new_note

pytestmark = pytest.mark.integration


@dataclass(frozen=True)
class Modules:
    database: Database

    async def write(self, *words: str, owner: AccountId = OWNER) -> Version:
        note = new_note(*((uuid4(), each) for each in words))
        return await Notes(self.database).create(owner, note)

    async def group(
        self, kind: GroupKind, note: Version, name: str, owner: AccountId = OWNER
    ) -> UUID:
        groups = NoteGroups(self.database, kind)
        group = await groups.create(owner, NewGroup(id=uuid4(), name=name))
        await groups.add_note(owner, group.id, note.note_id)
        return group.id

    async def names(
        self, query: ListQuery | None = None, owner: AccountId = OWNER
    ) -> list[str]:
        page = await NoteList(self.database).page(owner, query or ListQuery())
        return [note.name for note in page.notes]


Work = Callable[[Modules], Awaitable[None]]
Run = Callable[[Work], None]


@pytest.fixture
def run(two_accounts: Settings) -> Run:
    engine = create_engine(sqlalchemy_url(two_accounts.database_url))
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE object, note_group, note_type CASCADE"))
    engine.dispose()

    def with_modules(work: Work) -> None:
        async def main() -> None:
            database = Database(two_accounts.database_url)
            try:
                await work(Modules(database))
            finally:
                await database.close()

        asyncio.run(main())

    return with_modules


def test_a_note_is_listed_with_its_lines_type_and_labels(run: Run) -> None:
    async def work(modules: Modules) -> None:
        note = await modules.write("  ", "Rivers  of  London", "Built over.", "More")
        await modules.group(GroupKind.TAG, note, "water")
        await modules.group(GroupKind.TAG, note, "Cities")
        await modules.group(GroupKind.COLLECTION, note, "Research")
        types = NoteTypes(modules.database)
        book = await types.create(OWNER, NewNoteType(type_id=uuid4(), name="Book"))
        await types.set_type(OWNER, note.note_id, book.id)

        (listed,) = (await NoteList(modules.database).page(OWNER, ListQuery())).notes

        assert (listed.name, listed.preview) == ("Rivers of London", "Built over.")
        assert (listed.type_name, listed.labels) == ("Book", ("Cities", "water"))
        assert listed.edited_at == note.created_at

    run(work)


def test_the_last_saved_comes_first_and_shows_the_new_words(run: Run) -> None:
    async def work(modules: Modules) -> None:
        first = await modules.write("Old name")
        await modules.write("Second")
        await Notes(modules.database).save(OWNER, change(first, (uuid4(), "New name")))

        assert await modules.names() == ["New name", "Second"]

    run(work)


def test_title_order_ignores_capitals_and_puts_untitled_last(run: Run) -> None:
    async def work(modules: Modules) -> None:
        for words in ("", "banana", "Cherry", "apple"):
            await modules.write(words)

        ordered = await modules.names(ListQuery(order=ListOrder.TITLE))

        assert ordered == ["apple", "banana", "Cherry", ""]

    run(work)


@pytest.mark.parametrize("order", ListOrder)
def test_pages_give_every_note_once(run: Run, order: ListOrder) -> None:
    async def work(modules: Modules) -> None:
        for words in ("b", "", "a", "a", ""):
            await modules.write(words)
        seen: list[UUID] = []
        query = ListQuery(order=order, limit=2)

        while True:
            page = await NoteList(modules.database).page(OWNER, query)
            seen.extend(note.id for note in page.notes)
            if page.next is None:
                break
            query = query.model_copy(update={"after": page.next})

        everything = await NoteList(modules.database).page(
            OWNER, ListQuery(order=order)
        )
        assert seen == [note.id for note in everything.notes]
        assert len(set(seen)) == 5

    run(work)


@pytest.mark.parametrize("after", ["nonsense", "e30="])
def test_a_place_no_page_gave_is_refused(run: Run, after: str) -> None:
    async def work(modules: Modules) -> None:
        with pytest.raises(InvalidCursorError):
            await modules.names(ListQuery(after=after))

    run(work)


def test_filters_show_only_matching_notes(run: Run) -> None:
    async def work(modules: Modules) -> None:
        both = await modules.write("Both")
        label = await modules.group(GroupKind.TAG, both, "water")
        collection = await modules.group(GroupKind.COLLECTION, both, "Research")
        labelled = await modules.write("Labelled")
        await NoteGroups(modules.database, GroupKind.TAG).add_note(
            OWNER, label, labelled.note_id
        )
        types = NoteTypes(modules.database)
        book = await types.create(OWNER, NewNoteType(type_id=uuid4(), name="Book"))
        await types.set_type(OWNER, labelled.note_id, book.id)

        assert await modules.names(ListQuery(label_id=label)) == ["Labelled", "Both"]
        assert await modules.names(
            ListQuery(label_id=label, collection_id=collection)
        ) == ["Both"]
        assert await modules.names(ListQuery(type_id=book.id)) == ["Labelled"]
        assert await modules.names(ListQuery(untyped=True)) == ["Both"]
        # A tag is not a collection.
        assert await modules.names(ListQuery(collection_id=label)) == []

    run(work)


def test_notes_are_found_by_letters_in_their_name(run: Run) -> None:
    async def work(modules: Modules) -> None:
        await modules.write("The Salt Road", "rivers")
        await modules.write("", "  Old   survey map")
        await modules.write("100% sure")

        assert await modules.names(ListQuery(name="alt ro")) == ["The Salt Road"]
        assert await modules.names(ListQuery(name="SURVEY")) == ["Old survey map"]
        assert await modules.names(ListQuery(name="0%")) == ["100% sure"]
        # Only the name is looked in, and `_` is not a wildcard.
        assert await modules.names(ListQuery(name="rivers")) == []
        assert await modules.names(ListQuery(name="_")) == []
        assert await modules.names(ListQuery(name="salt"), owner=OTHER) == []

    run(work)


def test_captured_thoughts_are_not_listed(run: Run) -> None:
    async def work(modules: Modules) -> None:
        await modules.write("A note")
        await Inbox(modules.database).capture(OWNER, new_note((uuid4(), "A thought")))

        assert await modules.names() == ["A note"]
        assert await modules.names(ListQuery(order=ListOrder.TITLE)) == ["A note"]

    run(work)


def test_journal_pages_are_never_listed(run: Run) -> None:
    async def work(modules: Modules) -> None:
        await DailyPages(modules.database).page(OWNER, date(2026, 1, 31))
        await modules.write("A note")

        assert await modules.names() == ["A note"]

    run(work)


def test_another_account_sees_none_of_the_notes(run: Run) -> None:
    async def work(modules: Modules) -> None:
        mine = await modules.write("Private")
        label = await modules.group(GroupKind.TAG, mine, "water")
        await modules.write("Theirs", owner=OTHER)

        assert await modules.names(owner=OTHER) == ["Theirs"]
        assert await modules.names(ListQuery(label_id=label), owner=OTHER) == []

    run(work)
