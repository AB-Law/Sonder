"""Public: the day words that are in a note were first saved in it."""

from collections.abc import Collection
from datetime import date, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId, Accounts
from sonder.database.service import Database
from sonder.notes.journal_day import day_in
from sonder.notes.paragraphs import paragraphs_in
from sonder.notes.tables import ObjectRow, ObjectVersionRow

# A note saved many times has many whole documents, so read a few at a time.
_AT_A_TIME = 50


class FirstSaved:
    """Looks through the owner's saved versions. Another account's are not there."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._accounts = Accounts(database)

    async def days(
        self, owner: AccountId, note_id: UUID, words: Collection[str]
    ) -> dict[str, date]:
        """For each of these, the day of the oldest version of the note with it
        inside one paragraph, in the owner's time zone, or UTC if none is saved.
        Words that no version has are left out.
        """
        if not words:
            return {}
        zone = (await self._accounts.preferences(owner)).time_zone or "UTC"
        async with self._database.transaction() as session:
            found = await _search(session, owner, note_id, set(words))
        return {one: day_in(zone, saved_at) for one, saved_at in found.items()}


async def _search(
    session: AsyncSession, owner: AccountId, note_id: UUID, waiting: set[str]
) -> dict[str, datetime]:
    versions = (
        select(ObjectVersionRow.content, ObjectVersionRow.created_at)
        .join(ObjectRow, ObjectRow.id == ObjectVersionRow.object_id)
        .where(ObjectRow.owner_id == owner, ObjectRow.id == note_id)
        .order_by(ObjectVersionRow.number)
        .execution_options(yield_per=_AT_A_TIME)
    )
    found: dict[str, datetime] = {}
    # The session ends with its transaction, which closes the rest of the rows.
    async for content, saved_at in await session.stream(versions):
        texts = [paragraph.text for paragraph in paragraphs_in(content)]
        for words in [w for w in waiting if any(w in text for text in texts)]:
            found[words] = saved_at
            waiting.remove(words)
        if not waiting:
            break
    return found
