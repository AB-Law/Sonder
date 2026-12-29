"""The paragraphs found for a question, on a real database with a pretend model."""

from collections.abc import Callable
from uuid import UUID, uuid4

import pytest

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AccountModels
from sonder.notes.service import (
    MAIN_WORLD_ID,
    NewNote,
    NotePrivacy,
    Notes,
    PrivacyLevel,
    PrivacySetting,
    delete_note,
    move_to_world,
)
from sonder.search.question_service import (
    FoundPassages,
    MeaningState,
    Question,
    QuestionPassages,
)
from tests.accounts_in_database import OTHER, OWNER
from tests.extraction.builders import Setup
from tests.extraction.conftest import Work, run, two_accounts
from tests.notes.builders import change
from tests.search.test_meaning import Library

pytestmark = pytest.mark.integration
__all__ = ["run", "two_accounts"]

Run = Callable[[Work], None]


async def ask(
    library: Library,
    words: str,
    owner: AccountId = OWNER,
    world_id: UUID = MAIN_WORLD_ID,
) -> FoundPassages:
    models = AccountModels(
        library.setup.database, library.setup.settings, library.transport
    )
    finder = QuestionPassages(library.setup.database, models)
    return await finder.find(owner, Question(words=words, world_id=world_id))


async def texts(
    library: Library, words: str, world_id: UUID = MAIN_WORLD_ID
) -> list[str]:
    found = await ask(library, words, world_id=world_id)
    return [p.text for p in found.passages]


async def choose(setup: Setup, note: UUID, setting: PrivacySetting) -> None:
    await NotePrivacy(setup.database).choose(OWNER, note, setting)


def test_meaning_and_any_main_word_both_find(run: Run) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        note = await library.write("A diary", "Ambition wears a good coat")
        await library.write("Maya sold the shop")
        await library.write("Buy bin bags")

        found = await ask(library, "What have I written about Maya's power?")

        assert found.meaning is MeaningState.USED
        assert {p.text for p in found.passages} == {
            "Ambition wears a good coat",
            "Maya sold the shop",
        }
        [meant] = [p for p in found.passages if p.note_id == note]
        assert meant.note_name == "A diary"
        assert meant.level is PrivacyLevel.CLOUD_ALLOWED

    run(work)


def test_asst_4_others_deleted_and_no_ai_are_never_returned(run: Run) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        await library.write("Ambition, theirs", owner=OTHER)
        deleted = await library.write("Ambition, deleted")
        refused = await library.write("Ambition, no AI")
        await choose(setup, refused, PrivacySetting.NO_AI)
        async with setup.database.transaction() as session:
            await delete_note(session, OWNER, deleted)

        for off in (False, True):
            library.off = off
            assert await texts(library, "ambition") == []

    run(work)


def test_a_removed_paragraph_is_not_returned(run: Run) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        note = await library.write("Plans", "Ambition")
        notes = Notes(setup.database)
        before = await notes.latest(OWNER, note)
        kept = before.paragraphs[0]
        await notes.save(OWNER, change(before.version, (kept.id, kept.text)))

        assert await texts(library, "ambition") == []

    run(work)


def test_asst_5_with_the_model_off_a_shared_word_still_finds(run: Run) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        await library.write("The garden wall")
        library.off = True

        found = await ask(library, "When did we mend the wall?")

        assert found.meaning is MeaningState.UNAVAILABLE
        assert [p.text for p in found.passages] == ["The garden wall"]
        assert await texts(library, "what did I write?") == []

    run(work)


def test_asst_15_only_one_world_is_looked_in(run: Run) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        await library.write("Ambition in real life")
        story = await library.write("Ambition in the story")
        world = uuid4()
        async with setup.database.transaction() as session:
            await move_to_world(session, OWNER, [story], world)

        for off in (False, True):
            library.off = off
            assert await texts(library, "ambition") == ["Ambition in real life"]
            assert await texts(library, "ambition", world_id=world) == [
                "Ambition in the story"
            ]

    run(work)


def test_a_private_or_no_ai_name_does_not_slip_out(run: Run) -> None:
    async def work(setup: Setup) -> None:
        library = Library(setup)
        private = await library.write("The clinic")
        await choose(setup, private, PrivacySetting.LOCAL_ONLY)
        refused = await library.write("The secret")
        await choose(setup, refused, PrivacySetting.NO_AI)
        # The first line of each, which names it, links to one of those.
        for target, words in ((private, "Ambition"), (refused, "Monsoon")):
            await write_named_by_a_link(library, target, words)

        [by_private] = (await ask(library, "ambition")).passages
        [by_refused] = (await ask(library, "monsoon")).passages

        assert by_private.note_name == "see it"
        assert by_private.level is PrivacyLevel.LOCAL_ONLY
        assert by_refused.note_name == ""

    run(work)


async def write_named_by_a_link(library: Library, target: UUID, words: str) -> None:
    """A note whose first line, its name, links to another."""
    link = {"type": "noteLink", "attrs": {"noteId": str(target), "name": " it"}}
    first = [{"type": "text", "text": "see"}, link]
    second = [{"type": "text", "text": words}]
    lines = [
        {"type": "paragraph", "attrs": {"id": str(uuid4())}, "content": line}
        for line in (first, second)
    ]
    note = NewNote.model_validate(
        {
            "note_id": uuid4(),
            "version_id": uuid4(),
            "content": {"type": "doc", "content": lines},
        }
    )
    notes = Notes(library.setup.database)
    await notes.create(OWNER, note)
    store = await library.task.read(OWNER, await notes.latest(OWNER, note.note_id))
    async with library.setup.database.transaction() as session:
        await store(session)
