"""Stores a question in the browser tests' database, as if AI were unsure.

Used by web/e2e/review.spec.ts, which has no model to read with:
`python -m tests.e2e_review NAME FULL SHORT`. FULL mentions "NAME Lane" and
SHORT mentions "NAME", and it asks whether they are one person.
"""

import asyncio
import sys
from uuid import UUID

from pydantic import PostgresDsn

from sonder.database.service import Database, sqlalchemy_url
from sonder.graph.reason_service import stamp
from sonder.graph.service import (
    Findings,
    FoundKind,
    NewMention,
    NewSuggestion,
    NoteFindings,
)
from sonder.notes.service import Notes
from sonder.settings import Settings
from tests.e2e_api import DATABASE
from tests.e2e_owner import only_owner

REASON = "Both are about the same walk."


async def _store(
    database: Database, note_id: UUID, name: str, item: UUID | None
) -> None:
    # A copy of Sonder has one account.
    owner = await only_owner(database)
    note = await Notes(database).latest(owner, note_id)
    said = next(p for p in note.paragraphs if name in p.text)
    mention = NewMention(
        kind=FoundKind.PERSON, name=name, passage_id=said.id, quote=said.text
    )
    asked = (
        NewSuggestion(
            kind=FoundKind.PERSON,
            name=name,
            passage_id=said.id,
            quote=said.text,
            target_entity_id=item,
            reason=stamp(REASON, [(note_id, said.id)], {(note_id, said.id): said.text}),
        )
        if item
        else None
    )
    found = NoteFindings(
        note_id=note_id,
        mentions=(mention,),
        suggestions=(asked,) if asked else (),
    )
    await Findings(database).store(owner, found)


async def main(name: str, full: UUID, short: UUID) -> None:
    url = sqlalchemy_url(Settings().database_url).set(
        drivername="postgresql", database=DATABASE
    )
    database = Database(PostgresDsn(url.render_as_string(hide_password=False)))
    await _store(database, full, f"{name} Lane", None)
    (mention,) = (
        await Findings(database).of_note(await only_owner(database), full)
    ).mentions
    await _store(database, short, name, mention.entity_id)
    await database.close()


if __name__ == "__main__":
    name, full, short = sys.argv[1:]
    asyncio.run(main(name, UUID(full), UUID(short)))
