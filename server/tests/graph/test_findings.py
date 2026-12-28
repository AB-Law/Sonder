"""What AI found: storing it, rejecting it, and keeping it private and apart."""

import asyncio
from collections.abc import Awaitable, Callable, Iterator
from dataclasses import dataclass
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph.service import (
    Findings,
    FindingsError,
    FoundAcrossWorldsError,
    FoundKind,
    FoundNoteNotFoundError,
    Links,
    MentionNotFoundError,
    NewAiLink,
    NewLink,
    NewMention,
    NoteFindings,
    Origin,
    QuoteNotInNoteError,
    UnknownEntityError,
    read_decisions,
    read_graph_archive,
)
from sonder.library.service import NoteDeletion
from sonder.notes.service import (
    MAIN_WORLD_ID,
    Change,
    Notes,
    PrivacyLevel,
    move_to_world,
)
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER, add_account
from tests.conftest import empty_database, migrate
from tests.notes.builders import document, new_note

pytestmark = pytest.mark.integration

WORDS = "Priya met Arun in Madurai to talk about ambition."


@pytest.fixture(scope="module")
def settings() -> Iterator[Settings]:
    """A copy allows one account, so this database has that limit taken off."""
    with empty_database() as database:
        migrate(database)
        engine_settings = database
        asyncio.run(_allow_two_accounts(engine_settings))
        add_account(database, OWNER)
        add_account(database, OTHER)
        yield database


async def _allow_two_accounts(settings: Settings) -> None:
    database = Database(settings.database_url)
    async with database.transaction() as session:
        await session.execute(
            text("ALTER TABLE account DROP CONSTRAINT ck_account_only_one")
        )
    await database.close()


@dataclass(frozen=True)
class Stored:
    note_id: UUID
    version_id: UUID
    paragraph_id: UUID


@dataclass(frozen=True)
class World:
    database: Database
    notes: Notes
    findings: Findings
    links: Links

    async def note(self, words: str = WORDS, owner: AccountId = OWNER) -> Stored:
        paragraph_id = uuid4()
        sent = new_note((paragraph_id, words))
        version = await self.notes.create(owner, sent)
        return Stored(sent.note_id, version.id, paragraph_id)

    async def decisions(self) -> int:
        async with self.database.transaction() as session:
            return len(await read_decisions(session, OWNER))

    async def names(self) -> list[str]:
        async with self.database.transaction() as session:
            graph = await read_graph_archive(session, OWNER)
        return sorted(item.name for item in graph.entities)


Scenario = Callable[[World], Awaitable[None]]


@pytest.fixture
def run(settings: Settings) -> Callable[[Scenario], None]:
    def with_world(scenario: Scenario) -> None:
        async def main() -> None:
            database = Database(settings.database_url)
            try:
                async with database.transaction() as session:
                    await session.execute(text("TRUNCATE object, entity CASCADE"))
                world = World(
                    database, Notes(database), Findings(database), Links(database)
                )
                await scenario(world)
            finally:
                await database.close()

        asyncio.run(main())

    return with_world


Run = Callable[[Scenario], None]


def person(note: Stored, name: str = "Priya", quote: str = "Priya") -> NewMention:
    return NewMention(
        kind=FoundKind.PERSON, name=name, passage_id=note.paragraph_id, quote=quote
    )


def linked(note: Stored, target: Stored) -> NewAiLink:
    return NewAiLink(
        to_note_id=target.note_id, passage_id=note.paragraph_id, quote="ambition"
    )


def test_storing_twice_keeps_one_of_each(run: Run) -> None:
    async def scenario(world: World) -> None:
        note, target = await world.note(), await world.note("Ambition")
        found = NoteFindings(
            note_id=note.note_id,
            mentions=(person(note), person(note, " priya ")),
            links=(linked(note, target), linked(note, target)),
        )
        await world.findings.store(OWNER, found)
        first = await world.findings.of_note(OWNER, note.note_id)
        await world.findings.store(OWNER, found)

        assert await world.findings.of_note(OWNER, note.note_id) == first
        assert [x.name for x in first.mentions] == ["Priya"]
        assert [x.link.origin for x in first.links] == [Origin.AI]
        await world.findings.store(OWNER, NoteFindings(note_id=note.note_id))
        assert await world.names() == []
        assert await world.links.outgoing(OWNER, note.note_id) == ()

    run(scenario)


def test_one_bad_item_stores_nothing(run: Run) -> None:
    async def scenario(world: World) -> None:
        note = await world.note()
        made_up = person(note, "Kavin", "Kavin was there")
        found = NoteFindings(note_id=note.note_id, mentions=(person(note), made_up))
        with pytest.raises(QuoteNotInNoteError):
            await world.findings.store(OWNER, found)
        wrong = person(note).model_copy(update={"entity_id": uuid4()})
        found = NoteFindings(note_id=note.note_id, mentions=(person(note), wrong))
        with pytest.raises(UnknownEntityError):
            await world.findings.store(OWNER, found)

        assert await world.names() == []

    run(scenario)


def test_revw_1_a_rejected_link_does_not_come_back(run: Run) -> None:
    async def scenario(world: World) -> None:
        note, target = await world.note(), await world.note("Ambition")
        found = NoteFindings(note_id=note.note_id, links=(linked(note, target),))
        await world.findings.store(OWNER, found)
        (link,) = await world.links.outgoing(OWNER, note.note_id)
        await world.links.remove(OWNER, link.link.id)

        edit = Change.model_validate(
            {
                "note_id": note.note_id,
                "version_id": uuid4(),
                "based_on_id": note.version_id,
                "content": document((note.paragraph_id, WORDS + " Again.")),
            }
        )
        await world.notes.save(OWNER, edit)
        await world.findings.store(OWNER, found)

        assert await world.links.outgoing(OWNER, note.note_id) == ()
        # Nor the other way round.
        other = NewAiLink(
            to_note_id=note.note_id,
            passage_id=target.paragraph_id,
            quote="Ambition",
        )
        await world.findings.store(
            OWNER, NoteFindings(note_id=target.note_id, links=(other,))
        )
        assert await world.links.outgoing(OWNER, target.note_id) == ()

    run(scenario)


def test_a_rejected_item_does_not_come_back(run: Run) -> None:
    async def scenario(world: World) -> None:
        note = await world.note()
        found = NoteFindings(note_id=note.note_id, mentions=(person(note),))
        await world.findings.store(OWNER, found)
        (mention,) = (await world.findings.of_note(OWNER, note.note_id)).mentions
        with pytest.raises(MentionNotFoundError):
            await world.findings.reject_mention(OTHER, mention.mention_id)

        await world.findings.reject_mention(OWNER, mention.mention_id)
        await world.findings.store(OWNER, found)

        assert await world.names() == []
        assert await world.decisions() == 1

    run(scenario)


def test_your_links_and_the_ai_links_stay_separate(run: Run) -> None:
    async def scenario(world: World) -> None:
        note, mine, theirs = (
            await world.note(),
            await world.note("Mine"),
            await world.note("Found"),
        )
        yours = NewLink(
            link_id=uuid4(), from_note_id=note.note_id, to_note_id=mine.note_id
        )
        await world.links.create(OWNER, yours)
        found = NoteFindings(
            note_id=note.note_id, links=(linked(note, mine), linked(note, theirs))
        )
        await world.findings.store(OWNER, found)
        links = [x.link for x in await world.links.outgoing(OWNER, note.note_id)]
        assert sorted(x.origin for x in links) == [Origin.AI, Origin.YOU]

        # One you change becomes yours, and stays when the note is read again.
        (ai,) = [x for x in links if x.origin is Origin.AI]
        await world.links.rename(OWNER, ai.id, ai.kind)
        await world.findings.store(OWNER, NoteFindings(note_id=note.note_id))
        assert len(await world.links.outgoing(OWNER, note.note_id)) == 2

    run(scenario)


def test_findings_have_the_privacy_of_their_source(run: Run) -> None:
    async def scenario(world: World) -> None:
        note, target = await world.note(), await world.note("Ambition")
        found = NoteFindings(
            note_id=note.note_id,
            mentions=(person(note),),
            links=(linked(note, target),),
        )
        await world.findings.store(OWNER, found)
        async with world.database.transaction() as session:
            await session.execute(
                text(
                    "INSERT INTO note_privacy (owner_id, note_id, setting) "
                    "VALUES (:owner, :note, 'local_only')"
                ),
                {"owner": OWNER, "note": target.note_id},
            )

        shown = await world.findings.of_note(OWNER, note.note_id)

        assert [x.level for x in shown.mentions] == [PrivacyLevel.CLOUD_ALLOWED]
        assert [x.level for x in shown.links] == [PrivacyLevel.LOCAL_ONLY]

    run(scenario)


def test_another_account_cannot_see_or_change_them(run: Run) -> None:
    async def scenario(world: World) -> None:
        note = await world.note()
        found = NoteFindings(note_id=note.note_id, mentions=(person(note),))
        await world.findings.store(OWNER, found)
        theirs = await world.note(owner=OTHER)
        (mine,) = (await world.findings.of_note(OWNER, note.note_id)).mentions

        with pytest.raises(FoundNoteNotFoundError):
            await world.findings.of_note(OTHER, note.note_id)
        with pytest.raises(FoundNoteNotFoundError):
            await world.findings.store(OTHER, found)
        matched = person(theirs).model_copy(update={"entity_id": mine.entity_id})
        with pytest.raises(FindingsError):
            await world.findings.store(
                OTHER, NoteFindings(note_id=theirs.note_id, mentions=(matched,))
            )
        link = linked(theirs, note)
        with pytest.raises(FindingsError):
            await world.findings.store(
                OTHER, NoteFindings(note_id=theirs.note_id, links=(link,))
            )

    run(scenario)


def test_worlds_stay_separate_when_a_note_moves(run: Run) -> None:
    async def scenario(world: World) -> None:
        note, moved = await world.note(), await world.note()
        found = NoteFindings(note_id=note.note_id, mentions=(person(note),))
        await world.findings.store(OWNER, found)
        (first,) = (await world.findings.of_note(OWNER, note.note_id)).mentions
        again = person(moved).model_copy(update={"entity_id": first.entity_id})
        await world.findings.store(
            OWNER, NoteFindings(note_id=moved.note_id, mentions=(again,))
        )
        story = uuid4()

        async with world.database.transaction() as session:
            await move_to_world(session, OWNER, [moved.note_id], story)

        (there,) = (await world.findings.of_note(OWNER, moved.note_id)).mentions
        assert there.entity_id != first.entity_id
        async with world.database.transaction() as session:
            graph = await read_graph_archive(session, OWNER)
        assert {x.id: x.world_id for x in graph.entities} == {
            first.entity_id: MAIN_WORLD_ID,
            there.entity_id: story,
        }
        with pytest.raises(FoundAcrossWorldsError):
            await world.findings.store(
                OWNER, NoteFindings(note_id=moved.note_id, mentions=(again,))
            )
        with pytest.raises(FoundAcrossWorldsError):
            await world.findings.store(
                OWNER,
                NoteFindings(note_id=note.note_id, links=(linked(note, moved),)),
            )
        with pytest.raises(IntegrityError):
            async with world.database.transaction() as session:
                await session.execute(
                    text("UPDATE mention SET entity_id = :id WHERE note_id = :note"),
                    {"id": first.entity_id, "note": moved.note_id},
                )

    run(scenario)


def test_deleting_a_note_removes_what_was_found_and_decided(run: Run) -> None:
    async def scenario(world: World) -> None:
        note, target = await world.note(), await world.note("Ambition")
        found = NoteFindings(
            note_id=note.note_id,
            mentions=(person(note),),
            links=(linked(note, target),),
        )
        await world.findings.store(OWNER, found)
        (link,) = await world.links.outgoing(OWNER, note.note_id)
        await world.links.remove(OWNER, link.link.id)

        await NoteDeletion(world.database).delete(OWNER, note.note_id)

        assert await world.names() == []
        assert await world.decisions() == 0

    run(scenario)
