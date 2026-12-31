"""Relates two notes in the browser tests' database, as if AI had compared them.

Used by web/e2e/related.spec.ts, which has no model: `python -m tests.e2e_related
NOTE OTHER`. Each note's first paragraph is quoted whole.
"""

import asyncio
import sys
from uuid import UUID

from pydantic import PostgresDsn

from sonder.accounts.service import AccountId
from sonder.database.service import Database, sqlalchemy_url
from sonder.graph.related_service import NewRelated, Quoted, RelatedNotes
from sonder.notes.service import Notes
from sonder.settings import Settings
from tests.e2e_api import DATABASE
from tests.e2e_owner import only_owner

REASON = "Both are about rivers under roads."


async def _first(database: Database, owner: AccountId, note_id: UUID) -> Quoted:
    note = await Notes(database).latest(owner, note_id)
    paragraph = note.paragraphs[0]
    return Quoted(passage_id=paragraph.id, quote=paragraph.text)


async def main(note_id: UUID, other_id: UUID) -> None:
    url = sqlalchemy_url(Settings().database_url).set(
        drivername="postgresql", database=DATABASE
    )
    database = Database(PostgresDsn(url.render_as_string(hide_password=False)))
    # A copy of Sonder has one account.
    owner = await only_owner(database)
    new = NewRelated(
        to_note_id=other_id,
        reason=REASON,
        here=await _first(database, owner, note_id),
        there=await _first(database, owner, other_id),
    )
    async with database.transaction() as session:
        await RelatedNotes(database).store_in(
            session, owner, note_id, (new,), frozenset()
        )
    await database.close()


if __name__ == "__main__":
    note, other = (UUID(x) for x in sys.argv[1:])
    asyncio.run(main(note, other))
