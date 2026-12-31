"""Stores findings in the browser tests' database, as if AI had read a note.

Used by web/e2e/found.spec.ts, which has no model to read with:
`python -m tests.e2e_findings NOTE TARGET [ASKED]`. The note's first paragraph
with "Ada Okafor" is the sentence, and TARGET is linked from it. With ASKED, it
also asks whether the name means that note.
"""

import asyncio
import os
import sys
from uuid import UUID

from pydantic import PostgresDsn

from sonder.database.service import Database, sqlalchemy_url
from sonder.graph.service import (
    Findings,
    FoundKind,
    NewAiLink,
    NewMention,
    NewSuggestion,
    NoteFindings,
)
from sonder.notes.service import Notes
from sonder.settings import Settings
from tests.e2e_api import DATABASE
from tests.e2e_owner import only_owner

# A spec that must not meet another's note of this name gives its own.
PERSON = os.environ.get("E2E_PERSON", "Ada Okafor")


async def main(note_id: UUID, target_id: UUID, asked_id: UUID | None) -> None:
    url = sqlalchemy_url(Settings().database_url).set(
        drivername="postgresql", database=DATABASE
    )
    plain = url.set(drivername="postgresql").render_as_string(hide_password=False)
    database = Database(PostgresDsn(plain))
    # A copy of Sonder has one account.
    owner = await only_owner(database)
    note = await Notes(database).latest(owner, note_id)
    said = next(p for p in note.paragraphs if PERSON in p.text)
    person = NewMention(
        kind=FoundKind.PERSON, name=PERSON, passage_id=said.id, quote=said.text
    )
    link = NewAiLink(to_note_id=target_id, passage_id=said.id, quote=said.text)
    asked = (
        NewSuggestion(
            kind=FoundKind.PERSON,
            name=PERSON,
            passage_id=said.id,
            quote=said.text,
            target_note_id=asked_id,
        ),
    )
    found = NoteFindings(
        note_id=note_id,
        mentions=(person,),
        links=(link,),
        suggestions=asked if asked_id else (),
    )
    await Findings(database).store(owner, found)
    await database.close()


if __name__ == "__main__":
    note, target, *rest = (UUID(x) for x in sys.argv[1:])
    asyncio.run(main(note, target, rest[0] if rest else None))
