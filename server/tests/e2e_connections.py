"""Connects two notes in the browser tests' database, as if AI had compared them.

Used by web/e2e/connect.ts, as browser tests have no model:
`python -m tests.e2e_connections
NOTE OTHER REASON`. Each note's first paragraph is quoted whole.
"""

import asyncio
import sys
from uuid import UUID

from pydantic import PostgresDsn

from sonder.accounts.service import AccountId
from sonder.database.service import Database, sqlalchemy_url
from sonder.graph.connection_service import Connections, NewConnection, Side
from sonder.notes.service import Notes
from sonder.settings import Settings
from tests.e2e_api import DATABASE
from tests.e2e_owner import only_owner


async def _side(database: Database, owner: AccountId, note_id: UUID) -> Side:
    note = await Notes(database).latest(owner, note_id)
    paragraph = note.paragraphs[0]
    return Side(note_id=note_id, passage_id=paragraph.id, quote=paragraph.text)


async def main(note_id: UUID, other_id: UUID, reason: str) -> None:
    url = sqlalchemy_url(Settings().database_url).set(
        drivername="postgresql", database=DATABASE
    )
    database = Database(PostgresDsn(url.render_as_string(hide_password=False)))
    # A copy of Sonder has one account.
    owner = await only_owner(database)
    new = NewConnection(
        one=await _side(database, owner, note_id),
        other=await _side(database, owner, other_id),
        reason=reason,
    )
    async with database.transaction() as session:
        await Connections(database).store_in(session, owner, note_id, (new,))
    await database.close()


if __name__ == "__main__":
    note, other = (UUID(x) for x in sys.argv[1:3])
    asyncio.run(main(note, other, sys.argv[3]))
