"""Note types, fields and values on a real database, with two accounts."""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import uuid4

import pytest

from sonder.database.service import Database
from sonder.notes.service import (
    FieldDefinition,
    FieldExistsError,
    FieldKind,
    FieldValue,
    InvalidValueError,
    NewNoteType,
    NoteNotFoundError,
    Notes,
    NoteTypeExistsError,
    NoteTypeNotFoundError,
    NoteTypes,
    UnknownFieldError,
    ValueChanges,
)
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER
from tests.notes.builders import new_note

pytestmark = pytest.mark.integration

Work = Callable[[Notes, NoteTypes], Awaitable[None]]
Run = Callable[[Work], None]


@pytest.fixture
def run(two_accounts: Settings) -> Run:
    def with_types(work: Work) -> None:
        async def main() -> None:
            database = Database(two_accounts.database_url)
            try:
                await work(Notes(database), NoteTypes(database))
            finally:
                await database.close()

        asyncio.run(main())

    return with_types


def field(kind: FieldKind = FieldKind.TEXT, name: str = "Author") -> FieldDefinition:
    return FieldDefinition(id=uuid4(), name=name, kind=kind)


def book(*fields: FieldDefinition) -> NewNoteType:
    # A name of its own, as the tests share a database.
    return NewNoteType(type_id=uuid4(), name=f"Book {uuid4()}", fields=fields)


def values(*pairs: tuple[FieldDefinition, FieldValue | None]) -> ValueChanges:
    return ValueChanges(values={item.id: value for item, value in pairs})


def test_a_type_is_stored_with_its_fields_in_order(run: Run) -> None:
    author, pages = field(), field(FieldKind.NUMBER, "Pages")
    new = book(author, pages)

    async def work(_notes: Notes, types: NoteTypes) -> None:
        created = await types.create(OWNER, new)
        read = field(FieldKind.DATE, "Read on")
        grown = await types.add_field(OWNER, new.type_id, read)

        assert created.fields == (author, pages)
        assert grown.fields == (author, pages, read)
        # Sending either again changes nothing.
        assert await types.create(OWNER, new) == grown
        assert await types.add_field(OWNER, new.type_id, read) == grown
        assert grown in await types.all(OWNER)

    run(work)


def test_a_taken_name_or_id_is_refused(run: Run) -> None:
    author = field()
    new = book(author)

    async def work(_notes: Notes, types: NoteTypes) -> None:
        stored = await types.create(OWNER, new)
        same_name = new.model_copy(update={"type_id": uuid4(), "fields": ()})

        with pytest.raises(NoteTypeExistsError):
            await types.create(OWNER, same_name)
        with pytest.raises(NoteTypeExistsError):
            await types.create(OWNER, new.model_copy(update={"name": "Other"}))
        with pytest.raises(FieldExistsError):
            await types.add_field(OWNER, new.type_id, field(name="Author"))
        with pytest.raises(FieldExistsError):
            await types.create(OWNER, book(author))
        assert stored in await types.all(OWNER)

    run(work)


def test_a_wrong_value_changes_nothing(run: Run) -> None:
    author, pages = field(), field(FieldKind.NUMBER, "Pages")
    new, note = book(author, pages), new_note((uuid4(), "text"))

    async def work(notes: Notes, types: NoteTypes) -> None:
        await notes.create(OWNER, note)
        await types.create(OWNER, new)
        await types.set_type(OWNER, note.note_id, new.type_id)

        with pytest.raises(InvalidValueError):
            await types.set_values(
                OWNER, note.note_id, values((author, "Kalki"), (pages, "many"))
            )
        with pytest.raises(UnknownFieldError):
            await types.set_values(OWNER, note.note_id, values((field(), "x")))
        assert (await types.properties(OWNER, note.note_id)).values == {}

    run(work)


def test_a_value_can_be_changed_and_emptied(run: Run) -> None:
    author, pages = field(), field(FieldKind.NUMBER, "Pages")
    new, note = book(author, pages), new_note((uuid4(), "text"))

    async def work(notes: Notes, types: NoteTypes) -> None:
        await notes.create(OWNER, note)
        await types.create(OWNER, new)
        await types.set_type(OWNER, note.note_id, new.type_id)
        await types.set_values(
            OWNER, note.note_id, values((author, "Kalki"), (pages, 300))
        )

        after = await types.set_values(
            OWNER, note.note_id, values((author, None), (pages, 301))
        )

        assert after.values == {pages.id: 301}

    run(work)


def test_changing_the_type_loses_no_text_or_values(run: Run) -> None:
    author = field()
    first, second = book(author), book()
    note = new_note((uuid4(), "my thoughts"))

    async def work(notes: Notes, types: NoteTypes) -> None:
        await notes.create(OWNER, note)
        text = await notes.latest(OWNER, note.note_id)
        await types.create(OWNER, first)
        await types.create(OWNER, second)
        await types.set_type(OWNER, note.note_id, first.type_id)
        await types.set_values(OWNER, note.note_id, values((author, "Kalki")))

        for other in (second.type_id, None):
            changed = await types.set_type(OWNER, note.note_id, other)
            assert changed.values == {}
            assert await notes.latest(OWNER, note.note_id) == text

        back = await types.set_type(OWNER, note.note_id, first.type_id)
        assert back.values == {author.id: "Kalki"}

    run(work)


def test_another_account_cannot_see_or_use_a_type(run: Run) -> None:
    mine, theirs = book(field()), new_note((uuid4(), "their note"))

    async def work(notes: Notes, types: NoteTypes) -> None:
        stored = await types.create(OWNER, mine)
        await notes.create(OTHER, theirs)

        assert stored not in await types.all(OTHER)
        with pytest.raises(NoteTypeExistsError):
            await types.create(OTHER, mine)
        with pytest.raises(NoteTypeNotFoundError):
            await types.add_field(OTHER, mine.type_id, field(name="Theirs"))
        with pytest.raises(NoteTypeNotFoundError):
            await types.set_type(OTHER, theirs.note_id, mine.type_id)
        assert stored in await types.all(OWNER)

    run(work)


def test_another_account_cannot_read_or_change_properties(run: Run) -> None:
    author = field()
    new, note = book(author), new_note((uuid4(), "private"))

    async def work(notes: Notes, types: NoteTypes) -> None:
        await notes.create(OWNER, note)
        await types.create(OWNER, new)
        await types.set_type(OWNER, note.note_id, new.type_id)
        mine = await types.set_values(OWNER, note.note_id, values((author, "Kalki")))

        with pytest.raises(NoteNotFoundError):
            await types.properties(OTHER, note.note_id)
        with pytest.raises(NoteNotFoundError):
            await types.set_type(OTHER, note.note_id, None)
        with pytest.raises(NoteNotFoundError):
            await types.set_values(OTHER, note.note_id, values((author, "x")))
        assert await types.properties(OWNER, note.note_id) == mine

    run(work)
