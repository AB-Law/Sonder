"""Matching found names to what you have, with a stand-in for the model."""

import asyncio
import json
from collections.abc import Awaitable, Callable, Iterator
from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine, text

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import (
    AiGateway,
    Place,
    Prompt,
    Reply,
    StandInProvider,
    Usage,
)
from sonder.database.service import Database, sqlalchemy_url
from sonder.extraction.service import (
    Findings,
    FoundItem,
    FoundLink,
    ItemType,
    Matches,
    NameMatcher,
)
from sonder.graph.service import Findings as StoredFindings
from sonder.graph.service import LinkKind, Links
from sonder.notes.service import (
    DailyPages,
    NotePrivacy,
    Notes,
    PrivacySetting,
    move_to_world,
)
from sonder.settings import Settings
from tests.accounts_in_database import OTHER, OWNER, add_account
from tests.conftest import empty_database, migrate
from tests.notes.builders import change, new_note

pytestmark = pytest.mark.integration


@dataclass
class Model:
    """Gives one verdict for every paragraph after the first."""

    verdict: str = "same"
    received: list[Prompt] = field(default_factory=list[Prompt])
    model: str = "stand-in"

    price = StandInProvider("").price

    async def complete(self, prompt: Prompt) -> Reply:
        self.received.append(prompt)
        verdicts = [self.verdict] * (len(prompt.texts) - 1)
        answer = {"verdicts": verdicts, "reasons": ["Why."] * len(verdicts)}
        return Reply(answer=json.dumps(answer), usage=Usage())


@dataclass(frozen=True)
class Written:
    note_id: UUID
    paragraph_id: UUID


@dataclass
class Setup:
    database: Database
    local: Model = field(default_factory=Model)
    cloud: Model = field(default_factory=Model)

    async def note(self, *words: str, owner: AccountId = OWNER) -> Written:
        paragraphs = [(uuid4(), text) for text in words]
        new = new_note(*paragraphs)
        await Notes(self.database).create(owner, new)
        return Written(new.note_id, paragraphs[0][0])

    async def journal_page(self, words: str) -> Written:
        page = await DailyPages(self.database).page(OWNER, date(2026, 1, 1))
        version = page.note.version
        paragraph_id = uuid4()
        await Notes(self.database).save(OWNER, change(version, (paragraph_id, words)))
        return Written(version.note_id, paragraph_id)

    async def match(
        self,
        note: Written,
        quote: str,
        *names: str,
        links: tuple[FoundLink, ...] = (),
    ) -> Matches:
        items = tuple(
            FoundItem(
                type=ItemType.PERSON,
                name=name,
                quote=quote,
                paragraph_id=note.paragraph_id,
            )
            for name in names
        )
        findings = Findings(
            note_id=note.note_id, version_id=uuid4(), items=items, links=links
        )
        # Cloud first in the map: only the text's privacy decides.
        providers = {Place.CLOUD: self.cloud, Place.LOCAL: self.local}
        gateway = AiGateway(self.database, providers)
        return await NameMatcher(self.database, gateway).match(OWNER, findings)

    async def read_and_store(self, note: Written, quote: str, *names: str) -> Matches:
        matches = await self.match(note, quote, *names)
        await StoredFindings(self.database).store(OWNER, matches.found)
        return matches

    async def entities(self, note: Written) -> set[UUID]:
        found = await StoredFindings(self.database).of_note(OWNER, note.note_id)
        return {mention.entity_id for mention in found.mentions}

    @property
    def calls(self) -> int:
        return len(self.local.received) + len(self.cloud.received)


Work = Callable[[Setup], Awaitable[None]]


@pytest.fixture(scope="module")
def settings() -> Iterator[Settings]:
    """A copy allows one account, so this database has that limit taken off."""
    with empty_database() as database:
        migrate(database)
        engine = create_engine(sqlalchemy_url(database.database_url))
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE account DROP CONSTRAINT ck_account_only_one")
            )
        engine.dispose()
        add_account(database, OWNER)
        add_account(database, OTHER)
        yield database


@pytest.fixture
def run(settings: Settings) -> Callable[[Work], None]:
    def with_setup(work: Work) -> None:
        async def main() -> None:
            database = Database(settings.database_url)
            try:
                async with database.transaction() as session:
                    await session.execute(text("TRUNCATE object, ai_call CASCADE"))
                await work(Setup(database))
            finally:
                await database.close()

        asyncio.run(main())

    return with_setup


def test_a_name_with_nothing_like_it_asks_no_model(
    run: Callable[[Work], None],
) -> None:
    async def work(setup: Setup) -> None:
        story = await setup.note("Priya sang.")
        matches = await setup.match(story, "Priya", "Priya")
        assert setup.calls == 0
        assert matches.found.mentions[0].entity_id is None
        assert matches.found.links == ()

    run(work)


def test_a_sure_match_to_a_note_is_a_link(run: Callable[[Work], None]) -> None:
    async def work(setup: Setup) -> None:
        person = await setup.note("Priya", "She sings at the harbour.")
        story = await setup.note("Priya sang at the harbour.")
        matches = await setup.read_and_store(story, "Priya", "Priya")
        assert [x.to_note_id for x in matches.found.links] == [person.note_id]
        assert matches.found.suggestions == ()
        assert setup.cloud.received[0].texts == (
            "Priya sang at the harbour.",
            "Priya",
            "She sings at the harbour.",
        )
        # A link made before stands, without asking again.
        again = await setup.match(story, "Priya", "Priya")
        assert again.found.links == matches.found.links
        assert setup.calls == 1

    run(work)


def test_a_sure_match_to_an_item_uses_that_item(
    run: Callable[[Work], None],
) -> None:
    async def work(setup: Setup) -> None:
        first = await setup.note("Priya sings every night at the harbour.")
        await setup.read_and_store(first, "Priya", "Priya")
        second = await setup.note("Priya sang at the harbour once again.")
        await setup.read_and_store(second, "Priya", "Priya")
        assert await setup.entities(second) == await setup.entities(first)

    run(work)


def test_two_people_with_one_name_stay_apart(run: Callable[[Work], None]) -> None:
    async def work(setup: Setup) -> None:
        first = await setup.note("Sam fixes old boats down in Leeds.")
        await setup.read_and_store(first, "Sam", "Sam")
        setup.cloud.verdict = "different"
        second = await setup.note("Sam is now my new dentist.")
        matches = await setup.read_and_store(second, "Sam", "Sam")
        assert not await setup.entities(second) & await setup.entities(first)
        assert matches.found.suggestions == ()
        # Now there are two, so a third mention needs more than the name.
        setup.cloud.verdict = "unsure"
        third = await setup.note("Sam waved at me from over there.")
        matches = await setup.read_and_store(third, "Sam", "Sam")
        known = await setup.entities(first) | await setup.entities(second)
        assert not await setup.entities(third) & known
        assert len(matches.found.suggestions) == 2

    run(work)


def test_the_only_one_of_a_name_is_meant_unless_the_model_says_not(
    run: Callable[[Work], None],
) -> None:
    async def work(setup: Setup) -> None:
        setup.cloud.verdict = "unsure"
        first = await setup.note("Nani made far too much soup.")
        await setup.read_and_store(first, "Nani", "Nani")
        second = await setup.note("Nani rang me before breakfast.")
        matches = await setup.read_and_store(second, "Nani", "Nani")
        assert await setup.entities(second) == await setup.entities(first)
        assert matches.found.suggestions == ()
        assert setup.calls == 1

    run(work)


def test_in_doubt_the_item_mentioned_far_more_often_is_meant(
    run: Callable[[Work], None],
) -> None:
    async def work(setup: Setup) -> None:
        setup.cloud.verdict = "unsure"
        often = [await setup.note(f"Ro came by for tea, day {n}.") for n in range(4)]
        for note in often:
            await setup.read_and_store(note, "Ro", "Ro")
        setup.cloud.verdict = "different"
        once = await setup.note("Ro repaired the boiler at the office.")
        await setup.read_and_store(once, "Ro", "Ro")
        setup.cloud.verdict = "unsure"
        later = await setup.note("Ro rang me from the train.")
        matches = await setup.read_and_store(later, "Ro", "Ro")
        assert await setup.entities(later) == await setup.entities(often[0])
        # You are asked about the other one.
        asked = {s.target_entity_id for s in matches.found.suggestions}
        assert asked == await setup.entities(once)
        # Only the three newest mentions of each are shown.
        assert len(setup.cloud.received[-1].texts) == 1 + 3 + 1

    run(work)


def test_an_item_no_model_may_read_is_not_joined_by_its_name(
    run: Callable[[Work], None],
) -> None:
    async def work(setup: Setup) -> None:
        first = await setup.note("Nani made far too much soup.")
        await setup.read_and_store(first, "Nani", "Nani")
        privacy = NotePrivacy(setup.database)
        await privacy.choose(OWNER, first.note_id, PrivacySetting.NO_AI)
        second = await setup.note("Nani rang me before breakfast.")
        matches = await setup.read_and_store(second, "Nani", "Nani")
        assert not await setup.entities(second) & await setup.entities(first)
        assert len(matches.found.suggestions) == 1

    run(work)


def test_part_of_a_name_does_not_crowd_out_the_name_itself(
    run: Callable[[Work], None],
) -> None:
    async def work(setup: Setup) -> None:
        setup.cloud.verdict = "different"
        first = await setup.note("Sam fixes old boats down in Leeds.")
        await setup.read_and_store(first, "Sam", "Sam")
        for other in "ABCDEF":
            note = await setup.note(f"Sam {other} came along with us today.")
            await setup.read_and_store(note, f"Sam {other}", f"Sam {other}")
        setup.cloud.verdict = "same"
        story = await setup.note("Sam sold the last of his boats.")
        await setup.read_and_store(story, "Sam", "Sam")
        assert await setup.entities(story) == await setup.entities(first)

    run(work)


def test_part_of_a_name_is_only_ever_suggested(
    run: Callable[[Work], None],
) -> None:
    async def work(setup: Setup) -> None:
        person = await setup.note("Ada Okafor")
        story = await setup.note("Ada walked me down the road.")
        matches = await setup.match(story, "Ada", "Ada")
        assert matches.found.links == ()
        assert [s.target_note_id for s in matches.found.suggestions] == [person.note_id]

    run(work)


def test_two_sure_notes_are_left_to_you(run: Callable[[Work], None]) -> None:
    async def work(setup: Setup) -> None:
        await setup.note("Tom", "A baker.")
        await setup.note("Tom", "A pilot.")
        story = await setup.note("Tom waved.")
        matches = await setup.match(story, "Tom", "Tom")
        assert matches.found.links == ()
        assert len(matches.found.suggestions) == 2

    run(work)


def test_the_link_takes_the_kind_the_note_gave(
    run: Callable[[Work], None],
) -> None:
    async def work(setup: Setup) -> None:
        await setup.note("Ambition")
        story = await setup.note("Priya", "Priya is driven by ambition.")
        said = FoundLink(
            source="Priya",
            kind=LinkKind.CAUSES,
            target="ambition",
            quote="Priya",
            paragraph_id=story.paragraph_id,
        )
        matches = await setup.match(story, "Priya", "ambition", links=(said,))
        assert [x.kind for x in matches.found.links] == [LinkKind.CAUSES]

    run(work)


def test_a_removed_link_is_not_asked_about_again(
    run: Callable[[Work], None],
) -> None:
    async def work(setup: Setup) -> None:
        await setup.note("Priya")
        story = await setup.note("Priya sang.")
        await setup.read_and_store(story, "Priya", "Priya")
        links = Links(setup.database)
        (made,) = await links.outgoing(OWNER, story.note_id)
        await links.remove(OWNER, made.link.id)
        matches = await setup.match(story, "Priya", "Priya")
        assert matches.found.links == ()
        assert matches.found.suggestions == ()
        assert setup.calls == 1

    run(work)


def test_priv_3_a_name_known_from_the_journal_is_compared_at_home(
    run: Callable[[Work], None],
) -> None:
    async def work(setup: Setup) -> None:
        page = await setup.journal_page("Priya told me a secret.")
        await setup.read_and_store(page, "Priya", "Priya")
        await setup.note("Priya", "A character.")
        story = await setup.note("Priya sang.")
        await setup.match(story, "Priya", "Priya")
        assert setup.cloud.received == []
        assert "Priya told me a secret." in setup.local.received[-1].texts

    run(work)


def test_a_match_no_model_may_read_is_left_to_you(
    run: Callable[[Work], None],
) -> None:
    async def work(setup: Setup) -> None:
        hidden = await setup.note("Priya", "Nobody may read this.")
        privacy = NotePrivacy(setup.database)
        await privacy.choose(OWNER, hidden.note_id, PrivacySetting.NO_AI)
        story = await setup.note("Priya sang.")
        matches = await setup.match(story, "Priya", "Priya")
        assert setup.calls == 0
        assert [s.target_note_id for s in matches.found.suggestions] == [hidden.note_id]

    run(work)


def test_a_name_many_things_share_is_not_compared(
    run: Callable[[Work], None],
) -> None:
    async def work(setup: Setup) -> None:
        for job in ("a", "b", "c", "d", "e", "f"):
            await setup.note("Sam", job)
        story = await setup.note("Sam waved.")
        matches = await setup.match(story, "Sam", "Sam")
        assert setup.calls == 0
        assert len(matches.found.suggestions) == 6

    run(work)


def test_another_account_and_another_world_are_never_offered(
    run: Callable[[Work], None],
) -> None:
    async def work(setup: Setup) -> None:
        await setup.note("Priya", owner=OTHER)
        away = await setup.note("Priya")
        await move_apart(setup.database, away.note_id)
        story = await setup.note("Priya sang.")
        matches = await setup.match(story, "Priya", "Priya")
        assert setup.calls == 0
        assert matches.found.links == ()
        assert matches.found.suggestions == ()

    run(work)


async def move_apart(database: Database, note_id: UUID) -> None:
    """Into a world of its own, as a space marked "keep separate" does."""
    world = uuid4()
    async with database.transaction() as session:
        await move_to_world(session, OWNER, [note_id], world)
