"""What AI found, for the export and import tests: there is no endpoint yet."""

import asyncio
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph.service import (
    Findings,
    FoundKind,
    NewMention,
    NewSuggestion,
    NoteFindings,
)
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
