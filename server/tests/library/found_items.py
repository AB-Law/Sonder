"""What AI found, for the export and import tests: there is no endpoint yet."""

import asyncio
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph.connection_service import Connections, NewConnection, Side
from sonder.graph.contradiction_service import (
    Contradictions,
    Line,
    NewContradiction,
)
from sonder.graph.service import (
    Findings,
    FoundKind,
    NewMention,
    NewSuggestion,
    NoteFindings,
)
from sonder.graph.stated_view_service import NewView, StatedViews, Topic
from sonder.settings import Settings


def add_found_items(settings: Settings, note: str, paragraph: str) -> None:
    """A person and a place in the note, and the place then rejected."""

    async def main() -> None:
        database = Database(settings.database_url)
        findings, owner = Findings(database), AccountId(1)
        found = tuple(
            NewMention(kind=kind, name=name, passage_id=UUID(paragraph), quote=name)
            for kind, name in ((FoundKind.PERSON, "Other"), (FoundKind.PLACE, "note"))
        )
        asked = NewSuggestion(
            kind=FoundKind.PERSON,
            name="Other",
            passage_id=UUID(paragraph),
            quote="Other",
            target_note_id=UUID(note),
        )
        stored = NoteFindings(note_id=UUID(note), mentions=found, suggestions=(asked,))
        await findings.store(owner, stored)
        shown = await findings.of_note(owner, UUID(note))
        (place,) = [x for x in shown.mentions if x.kind is FoundKind.PLACE]
        await findings.reject_mention(owner, place.mention_id)
        await database.close()

    asyncio.run(main())


def add_connection(
    settings: Settings, one: tuple[str, str], other: tuple[str, str]
) -> None:
    """A connection between two notes, each given with one of its paragraphs."""

    async def main() -> None:
        database = Database(settings.database_url)
        first, second = (
            Side(note_id=UUID(note), passage_id=UUID(paragraph), quote="note")
            for note, paragraph in (one, other)
        )
        found = NewConnection(one=first, other=second, reason="Both are notes.")
        async with database.transaction() as session:
            await Connections(database).store_in(
                session, AccountId(1), first.note_id, (found,)
            )
        await database.close()

    asyncio.run(main())


def add_view(settings: Settings, note: str, paragraph: str) -> None:
    async def main() -> None:
        database = Database(settings.database_url)
        view = NewView(
            topic=Topic(name="note"), passage_id=UUID(paragraph), quote="note"
        )
        async with database.transaction() as session:
            await StatedViews(database).store_in(
                session, AccountId(1), UUID(note), (view,)
            )
        await database.close()

    asyncio.run(main())


def add_contradiction(
    settings: Settings, one: tuple[str, str], other: tuple[str, str]
) -> None:
    """A possible contradiction, each side a note and one of its paragraphs."""

    async def main() -> None:
        database = Database(settings.database_url)
        here, there = (
            Line(note_id=UUID(note), passage_id=UUID(paragraph), quote="note")
            for note, paragraph in (one, other)
        )
        found = NewContradiction(here=here, there=there, reason="Both cannot be.")
        async with database.transaction() as session:
            await Contradictions(database).store_in(
                session, AccountId(1), here.note_id, (), (found,)
            )
        await database.close()

    asyncio.run(main())
