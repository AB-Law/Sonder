"""Privacy of notes and paragraphs on a real database, with two accounts."""

from datetime import date
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text

from sonder.database.service import Database
from sonder.notes.service import (
    DailyPages,
    Inbox,
    NewNote,
    NoteHome,
    NoteNotFoundError,
    NotePrivacy,
    NoteReferences,
    Notes,
    PrivacyLevel,
    PrivacySetting,
    Sorting,
    delete_note,
    lock_for_deletion,
)
from tests.accounts_in_database import OTHER, OWNER
from tests.notes.builders import new_note
from tests.notes.conftest import InboxRun

pytestmark = pytest.mark.integration

CLOUD = PrivacyLevel.CLOUD_ALLOWED
LOCAL = PrivacyLevel.LOCAL_ONLY
NO_AI = PrivacyLevel.NO_AI


def linking(*targets: UUID) -> tuple[NewNote, UUID]:
    """A note with one paragraph that links to each target, and its ID."""
    key = uuid4()
    links = [
        {"type": "noteLink", "attrs": {"noteId": str(target), "name": "a name"}}
        for target in targets
    ]
    paragraph = {"type": "paragraph", "attrs": {"id": str(key)}, "content": links}
    note = NewNote.model_validate(
        {
            "note_id": uuid4(),
            "version_id": uuid4(),
            "content": {"type": "doc", "content": [paragraph]},
        }
    )
    return note, key


async def level(database: Database, note_id: UUID) -> PrivacyLevel:
    return (await NoteReferences(database).privacy(OWNER, [note_id]))[note_id]


async def paragraph_level(database: Database, note: NewNote, key: UUID) -> PrivacyLevel:
    keys = [(note.note_id, key)]
    found = await NoteReferences(database).paragraph_privacy(OWNER, keys)
    return found[keys[0]]


async def privacy_jobs(database: Database, note_id: UUID) -> int:
    query = text(
        "SELECT count(*) FROM procrastinate_jobs "
        "WHERE task_name = 'notes.privacy_changed' AND args->>'note_id' = :note"
    )
    async with database.transaction() as session:
        return await session.scalar(query, {"note": str(note_id)}) or 0


def test_ordinary_journal_and_inbox_defaults(inbox_run: InboxRun) -> None:
    async def work(database: Database) -> None:
        ordinary = new_note((uuid4(), "a story"))
        thought = new_note((uuid4(), "a thought"))
        await Notes(database).create(OWNER, ordinary)
        await Inbox(database).capture(OWNER, thought)
        page = await DailyPages(database).page(OWNER, date(2026, 1, 1))

        assert await level(database, ordinary.note_id) == CLOUD
        assert await level(database, thought.note_id) == LOCAL
        assert await level(database, page.note.version.note_id) == LOCAL

    inbox_run(work)


def test_a_journal_page_is_opted_in_and_withdrawn(inbox_run: InboxRun) -> None:
    async def work(database: Database) -> None:
        pages = DailyPages(database)
        first = (await pages.page(OWNER, date(2026, 1, 1))).note.version.note_id
        second = (await pages.page(OWNER, date(2026, 1, 2))).note.version.note_id
        privacy = NotePrivacy(database)

        opted = await privacy.choose(OWNER, first, PrivacySetting.CLOUD_ALLOWED)
        await privacy.choose(OWNER, first, PrivacySetting.CLOUD_ALLOWED)

        assert opted.level == CLOUD
        assert await level(database, second) == LOCAL
        assert await privacy_jobs(database, first) == 1

        withdrawn = await privacy.choose(OWNER, first, PrivacySetting.DEFAULT)

        assert withdrawn.level == LOCAL
        assert await privacy_jobs(database, first) == 2

    inbox_run(work)


def test_sorting_a_thought_makes_it_ordinary(inbox_run: InboxRun) -> None:
    async def work(database: Database) -> None:
        inbox = Inbox(database)
        thought = new_note((uuid4(), "an idea"))
        kept = new_note((uuid4(), "never for AI"))
        await inbox.capture(OWNER, thought)
        await inbox.capture(OWNER, kept)
        await NotePrivacy(database).choose(OWNER, kept.note_id, PrivacySetting.NO_AI)

        await inbox.sort(OWNER, thought.note_id, Sorting())
        await inbox.sort(OWNER, kept.note_id, Sorting())

        assert await level(database, thought.note_id) == CLOUD
        assert await privacy_jobs(database, thought.note_id) == 1
        assert await level(database, kept.note_id) == NO_AI
        # Only the choice: sorting did not change who may read it.
        assert await privacy_jobs(database, kept.note_id) == 1

    inbox_run(work)


def test_priv_9_a_link_to_a_thought_makes_its_paragraph_private(
    inbox_run: InboxRun,
) -> None:
    async def work(database: Database) -> None:
        thought = new_note((uuid4(), "a thought"))
        await Inbox(database).capture(OWNER, thought)
        story, linked = linking(thought.note_id)
        await Notes(database).create(OWNER, story)
        plain = new_note((key := uuid4(), "no links here"))
        await Notes(database).create(OWNER, plain)

        assert await level(database, story.note_id) == CLOUD
        assert await paragraph_level(database, story, linked) == LOCAL
        assert await paragraph_level(database, plain, key) == CLOUD

        await Inbox(database).sort(OWNER, thought.note_id, Sorting())

        assert await paragraph_level(database, story, linked) == CLOUD

    inbox_run(work)


def test_the_strictest_link_in_a_paragraph_wins(inbox_run: InboxRun) -> None:
    async def work(database: Database) -> None:
        open_note = new_note((uuid4(), "open"))
        secret = new_note((uuid4(), "secret"))
        for note in (open_note, secret):
            await Notes(database).create(OWNER, note)
        await NotePrivacy(database).choose(OWNER, secret.note_id, PrivacySetting.NO_AI)
        story, key = linking(open_note.note_id, secret.note_id)
        await Notes(database).create(OWNER, story)

        assert await paragraph_level(database, story, key) == NO_AI

    inbox_run(work)


def test_a_name_that_holds_a_private_link_stays_private(inbox_run: InboxRun) -> None:
    async def work(database: Database) -> None:
        thought = new_note((uuid4(), "a thought"))
        await Inbox(database).capture(OWNER, thought)
        middle, _ = linking(thought.note_id)
        await Notes(database).create(OWNER, middle)
        story, key = linking(middle.note_id)
        await Notes(database).create(OWNER, story)

        assert await paragraph_level(database, story, key) == LOCAL

    inbox_run(work)


def test_a_link_to_a_note_that_is_gone_is_private(inbox_run: InboxRun) -> None:
    async def work(database: Database) -> None:
        gone = new_note((uuid4(), "short lived"))
        await Notes(database).create(OWNER, gone)
        await NotePrivacy(database).choose(OWNER, gone.note_id, PrivacySetting.NO_AI)
        story, key = linking(gone.note_id)
        await Notes(database).create(OWNER, story)

        async with database.transaction() as session:
            await lock_for_deletion(session, OWNER, gone.note_id)
            await delete_note(session, OWNER, gone.note_id)

        assert await paragraph_level(database, story, key) == LOCAL
        assert await NoteReferences(database).privacy(OWNER, [gone.note_id]) == {}

    inbox_run(work)


def test_another_account_can_neither_read_nor_change_it(inbox_run: InboxRun) -> None:
    async def work(database: Database) -> None:
        key = uuid4()
        note = new_note((key, "mine"))
        await Notes(database).create(OWNER, note)
        privacy = NotePrivacy(database)
        await privacy.choose(OWNER, note.note_id, PrivacySetting.LOCAL_ONLY)
        references = NoteReferences(database)

        with pytest.raises(NoteNotFoundError):
            await privacy.get(OTHER, note.note_id)
        with pytest.raises(NoteNotFoundError):
            await privacy.choose(OTHER, note.note_id, PrivacySetting.CLOUD_ALLOWED)
        assert await references.privacy(OTHER, [note.note_id]) == {}
        assert await references.paragraph_privacy(OTHER, [(note.note_id, key)]) == {}
        assert await level(database, note.note_id) == LOCAL

    inbox_run(work)


def test_the_writer_is_told_the_place_and_what_is_held_back(
    inbox_run: InboxRun,
) -> None:
    async def work(database: Database) -> None:
        thought = new_note((uuid4(), "a thought"))
        await Inbox(database).capture(OWNER, thought)
        page = await DailyPages(database).page(OWNER, date(2026, 1, 2))
        story, key = linking(thought.note_id)
        await Notes(database).create(OWNER, story)
        privacy = NotePrivacy(database)

        told = await privacy.get(OWNER, story.note_id)
        assert (told.place, told.level) == (NoteHome.NOTE, CLOUD)
        assert told.held_back == (key,)
        assert (await privacy.get(OWNER, thought.note_id)).place is NoteHome.INBOX
        assert (
            await privacy.get(OWNER, page.note.version.note_id)
        ).place is NoteHome.JOURNAL

    inbox_run(work)
