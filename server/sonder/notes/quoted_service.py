"""Public: the date to show beside words quoted from a note."""

from collections.abc import Collection
from datetime import date, datetime
from uuid import UUID

from sqlalchemy import and_, select, true

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes.daily_tables import DailyPageRow
from sonder.notes.last_edit import last_edit
from sonder.notes.schemas import Frozen
from sonder.notes.tables import ObjectRow


class NoteDate(Frozen):
    # Set only for a journal page: the day it is the page of.
    journal_day: date | None
    edited_at: datetime


class NoteDates:
    """Looks up the owner's notes by ID. Another account's note is not there."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def of(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> dict[UUID, NoteDate]:
        edit = last_edit(ObjectRow.id)
        query = (
            select(ObjectRow.id, DailyPageRow.day, edit.c.edited_at)
            .select_from(ObjectRow)
            .join(edit, true())
            .outerjoin(
                DailyPageRow,
                and_(
                    DailyPageRow.note_id == ObjectRow.id,
                    DailyPageRow.owner_id == owner,
                ),
            )
            .where(ObjectRow.owner_id == owner, ObjectRow.id.in_(note_ids))
        )
        async with self._database.transaction() as session:
            rows = await session.execute(query)
            return {
                note_id: NoteDate(journal_day=day, edited_at=edited_at)
                for note_id, day, edited_at in rows
            }
