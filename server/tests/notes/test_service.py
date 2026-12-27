"""Creating, saving and reading notes, on a real database."""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import UUID, uuid4

import pytest
from sqlalchemy import func, select

from sonder.database.service import Database
from sonder.notes.service import (
    Change,
    NewNote,
    NoteExistsError,
    NoteNotFoundError,
    Notes,
    UnknownBaseError,
    Version,
    VersionIdReusedError,
)
from sonder.notes.tables import ObjectVersionRow, PassageRow
from sonder.settings import Settings

pytestmark = pytest.mark.integration

Work = Callable[[Notes, Database], Awaitable[None]]
Run = Callable[[Work], None]


@pytest.fixture
def run(migrated_database: Settings) -> Run:
    def with_notes(work: Work) -> None:
        async def main() -> None:
            database = Database(migrated_database.database_url)
            try:
                await work(Notes(database), database)
            finally:
                await database.close()

        asyncio.run(main())

    return with_notes


def document(*paragraphs: tuple[UUID, str]) -> dict[str, object]:
    return {
        "type": "doc",
        "content": [
            {
                "type": "paragraph",
                "attrs": {"id": str(paragraph_id)},
                "content": [{"type": "text", "text": words}],
            }
            for paragraph_id, words in paragraphs
        ],
    }


def new_note(*paragraphs: tuple[UUID, str]) -> NewNote:
    return NewNote.model_validate(
        {"note_id": uuid4(), "version_id": uuid4(), "content": document(*paragraphs)}
    )


def change(based_on: Version, *paragraphs: tuple[UUID, str]) -> Change:
    return Change.model_validate(
        {
            "note_id": based_on.note_id,
            "version_id": uuid4(),
            "based_on_id": based_on.id,
            "content": document(*paragraphs),
        }
    )


async def version_count(database: Database, note_id: UUID) -> int:
    async with database.transaction() as session:
        counts = await session.scalars(
            select(func.count()).where(ObjectVersionRow.object_id == note_id)
        )
        return counts.one()


async def passages(database: Database, note_id: UUID) -> dict[UUID, PassageRow]:
    async with database.transaction() as session:
        rows = await session.scalars(
            select(PassageRow).where(PassageRow.object_id == note_id)
        )
        return {row.id: row for row in rows}


def test_a_created_note_reads_back_exactly(run: Run) -> None:
    paragraph = uuid4()
    new = new_note((paragraph, "हिन्दी தமிழ் 👩🏽‍💻 🌱"))

    async def work(notes: Notes, _database: Database) -> None:
        created = await notes.create(new)
        note = await notes.latest(new.note_id)

        assert note.version == created
        assert note.version.content == new.content
        assert [(p.id, p.text) for p in note.paragraphs] == [
            (paragraph, "हिन्दी தமிழ் 👩🏽‍💻 🌱")
        ]

    run(work)


def test_a_second_save_adds_a_version_and_keeps_the_first(run: Run) -> None:
    new = new_note((uuid4(), "first"))

    async def work(notes: Notes, _database: Database) -> None:
        first = await notes.create(new)
        saved = await notes.save(change(first, (uuid4(), "second")))

        assert saved.unseen is None
        assert saved.version.number == 2
        assert (await notes.latest(new.note_id)).version == saved.version
        assert await notes.version(new.note_id, first.id) == first

    run(work)


def test_two_saves_from_the_same_version_keep_both_texts(run: Run) -> None:
    paragraph = uuid4()
    new = new_note((paragraph, "start"))

    async def work(notes: Notes, _database: Database) -> None:
        start = await notes.create(new)
        laptop = await notes.save(change(start, (paragraph, "from the laptop")))
        late = change(start, (paragraph, "from the phone"))
        phone = await notes.save(late)

        assert phone.unseen == laptop.version
        assert await notes.version(new.note_id, laptop.version.id) == laptop.version
        assert (await notes.latest(new.note_id)).version == phone.version
        # A repeated save is told about the same conflict.
        assert await notes.save(late) == phone

    run(work)


def test_saves_that_arrive_together_are_both_kept(run: Run) -> None:
    new = new_note((uuid4(), "start"))

    async def work(notes: Notes, _database: Database) -> None:
        start = await notes.create(new)
        results = await asyncio.gather(
            notes.save(change(start, (uuid4(), "one"))),
            notes.save(change(start, (uuid4(), "two"))),
        )

        assert sorted(saved.version.number for saved in results) == [2, 3]
        assert [saved.unseen for saved in results].count(None) == 1

    run(work)


def test_a_paragraph_keeps_its_id_when_its_words_change(run: Run) -> None:
    kept, edited, removed = uuid4(), uuid4(), uuid4()
    new = new_note((kept, "same"), (edited, "before"), (removed, "gone"))

    async def work(notes: Notes, database: Database) -> None:
        first = await notes.create(new)
        second = await notes.save(change(first, (edited, "after"), (kept, "same")))
        rows = await passages(database, new.note_id)

        assert (rows[edited].text, rows[edited].position) == ("after", 0)
        assert rows[edited].changed_in_id == second.version.id
        assert (rows[kept].position, rows[kept].changed_in_id) == (1, first.id)
        assert (rows[removed].text, rows[removed].position) == ("gone", None)

        third = await notes.save(change(second.version, (removed, "gone")))
        rows = await passages(database, new.note_id)

        assert (rows[removed].position, rows[removed].changed_in_id) == (
            0,
            third.version.id,
        )

    run(work)


def test_save_3_the_same_change_sent_twice_is_stored_once(run: Run) -> None:
    new = new_note((uuid4(), "start"))

    async def work(notes: Notes, database: Database) -> None:
        first, again = await asyncio.gather(notes.create(new), notes.create(new))
        edit = change(first, (uuid4(), "edited"))
        saved, repeated = await asyncio.gather(notes.save(edit), notes.save(edit))

        assert first == again
        assert saved == repeated
        assert await version_count(database, new.note_id) == 2
        # A late copy of the first request must not undo the newer text.
        await notes.create(new)
        assert (await notes.latest(new.note_id)).version == saved.version

    run(work)


def test_a_used_id_with_a_different_text_is_refused(run: Run) -> None:
    new = new_note((uuid4(), "start"))

    async def work(notes: Notes, database: Database) -> None:
        first = await notes.create(new)
        other_words = change(first, (uuid4(), "different"))

        with pytest.raises(VersionIdReusedError):
            await notes.save(other_words.model_copy(update={"version_id": first.id}))
        with pytest.raises(NoteExistsError):
            await notes.create(new.model_copy(update={"version_id": uuid4()}))
        assert await version_count(database, new.note_id) == 1

    run(work)


def test_what_is_not_there_is_refused(run: Run) -> None:
    mine = new_note((uuid4(), "mine"))
    other = new_note((uuid4(), "other"))

    async def work(notes: Notes, database: Database) -> None:
        first = await notes.create(mine)
        theirs = await notes.create(other)
        edit = change(first, (uuid4(), "edited"))

        with pytest.raises(UnknownBaseError):
            await notes.save(edit.model_copy(update={"based_on_id": theirs.id}))
        with pytest.raises(NoteNotFoundError):
            await notes.save(edit.model_copy(update={"note_id": uuid4()}))
        with pytest.raises(NoteNotFoundError):
            await notes.latest(uuid4())
        with pytest.raises(NoteNotFoundError):
            await notes.version(mine.note_id, theirs.id)
        assert await version_count(database, mine.note_id) == 1

    run(work)
