"""Stores a possible contradiction in the browser tests' database, as if AI had.

Used by web/e2e/contradictions.spec.ts, which has no model: `python -m
tests.e2e_contradictions NOTE OTHER`. Each note's first paragraph is quoted whole.
"""

import asyncio
import sys
from uuid import UUID

from pydantic import PostgresDsn

from sonder.database.service import Database, sqlalchemy_url
from sonder.graph.contradiction_service import (
    Contradictions,
    Line,
    NewContradiction,
)
from sonder.notes.service import Notes
from sonder.settings import Settings
from tests.e2e_api import DATABASE
from tests.e2e_owner import only_owner


async def main(note_id: UUID, other_id: UUID) -> None:
    url = sqlalchemy_url(Settings().database_url).set(
        drivername="postgresql", database=DATABASE
    )
    database = Database(PostgresDsn(url.render_as_string(hide_password=False)))
    # A copy of Sonder has one account.
    owner = await only_owner(database)
    lines: list[Line] = []
    for one in (note_id, other_id):
        first = (await Notes(database).latest(owner, one)).paragraphs[0]
        lines.append(Line(note_id=one, passage_id=first.id, quote=first.text))
    found = NewContradiction(here=lines[0], there=lines[1], reason="Both cannot be.")
    async with database.transaction() as session:
        await Contradictions(database).store_in(session, owner, note_id, (), (found,))
    await database.close()


if __name__ == "__main__":
    asyncio.run(main(UUID(sys.argv[1]), UUID(sys.argv[2])))
