"""Choosing between two versions of a note, on the database."""

import asyncio
from uuid import UUID, uuid4

import pytest

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes.service import (
    Choice,
    Conflict,
    ConflictChangedError,
    Conflicts,
    NoteNotFoundError,
    Notes,
    Version,
)
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER
from tests.notes.builders import Run, Work, change, new_note

pytestmark = pytest.mark.integration

PARAGRAPH = uuid4()


@pytest.fixture
def run(two_accounts: Settings) -> Run:
    def with_notes(work: Work) -> None:
        async def main() -> None:
            database = Database(two_accounts.database_url)
            try:
                await work(Notes(database), database)
            finally:
                await database.close()

        asyncio.run(main())

    return with_notes


async def two_devices(notes: Notes, owner: AccountId = OWNER) -> tuple[Version, ...]:
    """The first text, then two written from it, in the order they arrived."""
    first = await notes.create(owner, new_note((PARAGRAPH, "start")))
    laptop = (await notes.save(owner, change(first, (PARAGRAPH, "laptop")))).version
    phone = (await notes.save(owner, change(first, (PARAGRAPH, "phone")))).version
    return first, laptop, phone


def choosing(conflict: Conflict, keep: Version) -> Choice:
    return Choice(
        note_id=conflict.latest.note_id,
        latest_id=conflict.latest.id,
        other_id=conflict.other.id,
        keep_id=keep.id,
        version_id=uuid4(),
    )


async def asked(conflicts: Conflicts, note_id: UUID) -> Conflict:
    found = await conflicts.waiting(OWNER, note_id)
    assert found is not None
    return found


def test_two_devices_are_asked_about_until_one_is_kept(run: Run) -> None:
    async def work(notes: Notes, database: Database) -> None:
        conflicts = Conflicts(database)
        _, laptop, phone = await two_devices(notes)
        found = await asked(conflicts, phone.note_id)
        assert (found.latest.id, found.other.id) == (phone.id, laptop.id)

        kept = await conflicts.choose(OWNER, choosing(found, keep=found.latest))

        assert kept.id == phone.id
        assert await conflicts.waiting(OWNER, phone.note_id) is None
        assert len(await notes.history(OWNER, phone.note_id)) == 3

    run(work)


def test_keeping_the_other_saves_it_again_and_a_resend_adds_nothing(run: Run) -> None:
    async def work(notes: Notes, database: Database) -> None:
        conflicts = Conflicts(database)
        _, _, phone = await two_devices(notes)
        found = await asked(conflicts, phone.note_id)
        choice = choosing(found, keep=found.other)

        kept = await conflicts.choose(OWNER, choice)
        again = await conflicts.choose(OWNER, choice)

        assert kept.id == again.id == choice.version_id
        assert kept.based_on_id == phone.id
        note = await notes.latest(OWNER, phone.note_id)
        assert [p.text for p in note.paragraphs] == ["laptop"]
        assert await conflicts.waiting(OWNER, phone.note_id) is None
        assert len(await notes.history(OWNER, phone.note_id)) == 4

    run(work)


def test_later_writing_on_one_side_is_what_is_offered(run: Run) -> None:
    async def work(notes: Notes, database: Database) -> None:
        conflicts = Conflicts(database)
        _, laptop, phone = await two_devices(notes)
        more = (await notes.save(OWNER, change(laptop, (PARAGRAPH, "more")))).version

        found = await asked(conflicts, phone.note_id)

        assert (found.latest.id, found.other.id) == (more.id, phone.id)

    run(work)


def test_a_choice_about_an_outdated_pair_is_refused(run: Run) -> None:
    async def work(notes: Notes, database: Database) -> None:
        conflicts = Conflicts(database)
        _, _, phone = await two_devices(notes)
        found = await asked(conflicts, phone.note_id)
        await notes.save(OWNER, change(phone, (PARAGRAPH, "newer")))

        with pytest.raises(ConflictChangedError):
            await conflicts.choose(OWNER, choosing(found, keep=found.other))

    run(work)


def test_a_different_choice_made_elsewhere_is_refused(run: Run) -> None:
    async def work(notes: Notes, database: Database) -> None:
        conflicts = Conflicts(database)
        _, _, phone = await two_devices(notes)
        found = await asked(conflicts, phone.note_id)
        await conflicts.choose(OWNER, choosing(found, keep=found.latest))

        with pytest.raises(ConflictChangedError):
            await conflicts.choose(OWNER, choosing(found, keep=found.other))

    run(work)


def test_two_devices_that_wrote_the_same_are_not_asked_about(run: Run) -> None:
    async def work(notes: Notes, database: Database) -> None:
        first = await notes.create(OWNER, new_note((PARAGRAPH, "start")))
        for _ in range(2):
            await notes.save(OWNER, change(first, (PARAGRAPH, "same")))

        assert await Conflicts(database).waiting(OWNER, first.note_id) is None

    run(work)


def test_another_account_cannot_see_or_choose(run: Run) -> None:
    async def work(notes: Notes, database: Database) -> None:
        conflicts = Conflicts(database)
        _, _, phone = await two_devices(notes)
        found = await asked(conflicts, phone.note_id)

        with pytest.raises(NoteNotFoundError):
            await conflicts.waiting(OTHER, phone.note_id)
        with pytest.raises(NoteNotFoundError):
            await conflicts.choose(OTHER, choosing(found, keep=found.other))
        assert await asked(conflicts, phone.note_id) == found

    run(work)
