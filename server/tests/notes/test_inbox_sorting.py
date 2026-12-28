"""Listing and sorting the Inbox, on a real database."""

from uuid import UUID, uuid4

import pytest

from sonder.database.service import Database
from sonder.notes.service import (
    GroupKind,
    GroupNotFoundError,
    Inbox,
    ListQuery,
    NewGroup,
    NewNote,
    NewNoteType,
    NoteGroups,
    NoteList,
    NoteReferences,
    Notes,
    NoteTypeNotFoundError,
    NoteTypes,
    NotInInboxError,
    Sorting,
    Title,
)
from tests.accounts_in_database import OTHER, OWNER
from tests.notes.builders import new_note
from tests.notes.conftest import InboxRun

pytestmark = pytest.mark.integration


async def _capture(database: Database, *words: str) -> NewNote:
    new = new_note(*((uuid4(), line) for line in words))
    await Inbox(database).capture(OWNER, new)
    return new


def _title(words: str) -> Title:
    return Title(words=words, version_id=uuid4(), paragraph_id=uuid4())


async def _in_library(database: Database) -> list[UUID]:
    page = await NoteList(database).page(OWNER, ListQuery())
    return [note.id for note in page.notes]


def test_waiting_thoughts_are_listed_newest_first(inbox_run: InboxRun) -> None:
    async def work(database: Database) -> None:
        older = await _capture(database, "first")
        newer = await _capture(database, "second", "more of it")

        waiting = await Inbox(database).waiting(OWNER)

        assert [(t.note_id, t.words) for t in waiting] == [
            (newer.note_id, "second\nmore of it"),
            (older.note_id, "first"),
        ]

    inbox_run(work)


def test_a_sorted_thought_leaves_the_inbox_and_keeps_its_versions(
    inbox_run: InboxRun,
) -> None:
    async def work(database: Database) -> None:
        new = await _capture(database, "the river had a name")
        notes = Notes(database)
        inbox = Inbox(database)

        await inbox.sort(OWNER, new.note_id, Sorting(title=_title("Rivers")))

        assert await inbox.waiting(OWNER) == []
        assert not await NoteReferences(database).inbox_notes(OWNER, [new.note_id])
        assert await _in_library(database) == [new.note_id]
        first = await notes.version(OWNER, new.note_id, new.version_id)
        assert first.content == new.content
        latest = await notes.latest(OWNER, new.note_id)
        assert latest.version.based_on_id == new.version_id
        assert [p.text for p in latest.paragraphs] == [
            "Rivers",
            "the river had a name",
        ]

    inbox_run(work)


def test_sorting_with_nothing_chosen_leaves_the_text_alone(inbox_run: InboxRun) -> None:
    async def work(database: Database) -> None:
        new = await _capture(database, "as it was")

        await Inbox(database).sort(OWNER, new.note_id, Sorting())

        latest = await Notes(database).latest(OWNER, new.note_id)
        assert latest.version.id == new.version_id

    inbox_run(work)


def test_a_type_collection_and_label_are_given(inbox_run: InboxRun) -> None:
    async def work(database: Database) -> None:
        new = await _capture(database, "a place")
        type_id = uuid4()
        types = NoteTypes(database)
        await types.create(OWNER, NewNoteType(type_id=type_id, name=f"T{type_id}"))
        collections = NoteGroups(database, GroupKind.COLLECTION)
        tags = NoteGroups(database, GroupKind.TAG)
        city = await collections.create(OWNER, NewGroup(id=uuid4(), name=f"C{uuid4()}"))
        water = await tags.create(OWNER, NewGroup(id=uuid4(), name=f"L{uuid4()}"))

        await Inbox(database).sort(
            OWNER,
            new.note_id,
            Sorting(type_id=type_id, collection_id=city.id, label_ids=(water.id,)),
        )

        assert (await types.properties(OWNER, new.note_id)).type_id == type_id
        assert await collections.of_note(OWNER, new.note_id) == [city]
        assert await tags.of_note(OWNER, new.note_id) == [water]

    inbox_run(work)


@pytest.mark.parametrize(
    ("sorting", "refusal"),
    [
        (Sorting(title=_title("x"), type_id=uuid4()), NoteTypeNotFoundError),
        (Sorting(title=_title("x"), label_ids=(uuid4(),)), GroupNotFoundError),
    ],
)
def test_a_refused_sort_changes_nothing(
    inbox_run: InboxRun, sorting: Sorting, refusal: type[Exception]
) -> None:
    async def work(database: Database) -> None:
        new = await _capture(database, "stays")

        with pytest.raises(refusal):
            await Inbox(database).sort(OWNER, new.note_id, sorting)

        assert len(await Inbox(database).waiting(OWNER)) == 1
        latest = await Notes(database).latest(OWNER, new.note_id)
        assert latest.version.id == new.version_id

    inbox_run(work)


def test_another_account_cannot_see_or_sort_my_thought(inbox_run: InboxRun) -> None:
    async def work(database: Database) -> None:
        new = await _capture(database, "mine")
        inbox = Inbox(database)

        assert await inbox.waiting(OTHER) == []
        with pytest.raises(NotInInboxError):
            await inbox.sort(OTHER, new.note_id, Sorting(title=_title("theirs")))

        latest = await Notes(database).latest(OWNER, new.note_id)
        assert latest.version.id == new.version_id
        assert len(await inbox.waiting(OWNER)) == 1

    inbox_run(work)


def test_a_note_that_is_not_waiting_is_refused(inbox_run: InboxRun) -> None:
    async def work(database: Database) -> None:
        new = new_note((uuid4(), "a finished note"))
        await Notes(database).create(OWNER, new)

        with pytest.raises(NotInInboxError):
            await Inbox(database).sort(OWNER, new.note_id, Sorting())

    inbox_run(work)
