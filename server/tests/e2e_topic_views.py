"""Stores views in the browser tests' database, as if AI had found them.

Used by web/e2e/topic-views.spec.ts, which has no model: `python -m
tests.e2e_topic_views TOPIC NOTE...`. Each note's first paragraph is quoted
whole, as a view on the topic's note.
"""

import asyncio
import sys
from uuid import UUID

from pydantic import PostgresDsn

from sonder.database.service import Database, sqlalchemy_url
from sonder.graph.stated_view_service import NewView, StatedViews, Topic
from sonder.notes.service import Notes
from sonder.settings import Settings
from tests.e2e_api import DATABASE
from tests.e2e_owner import only_owner


async def main(topic_id: UUID, note_ids: list[UUID]) -> None:
    url = sqlalchemy_url(Settings().database_url).set(
        drivername="postgresql", database=DATABASE
    )
    database = Database(PostgresDsn(url.render_as_string(hide_password=False)))
    # A copy of Sonder has one account.
    owner = await only_owner(database)
    notes = Notes(database)
    name = (await notes.latest(owner, topic_id)).paragraphs[0].text
    topic = Topic(name=name, note_id=topic_id)
    for note_id in note_ids:
        first = (await notes.latest(owner, note_id)).paragraphs[0]
        view = NewView(passage_id=first.id, quote=first.text, topic=topic)
        async with database.transaction() as session:
            await StatedViews(database).store_in(session, owner, note_id, (view,))
    await database.close()


if __name__ == "__main__":
    first_id, *others = (UUID(value) for value in sys.argv[1:])
    asyncio.run(main(first_id, others))
