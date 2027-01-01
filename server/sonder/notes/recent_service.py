"""Public: the notes edited last, and today's journal page without making it.

For the Home page. Nothing here writes.
"""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import exists, func, select, true

from sonder.accounts.service import AccountId, Accounts
from sonder.database.service import Database
from sonder.notes import daily_repository, list_repository
from sonder.notes.daily_schemas import NoTimeZoneError
from sonder.notes.daily_tables import DailyPageRow
from sonder.notes.inbox_tables import InboxNoteRow
from sonder.notes.journal_day import day_in
from sonder.notes.last_edit import last_edit
from sonder.notes.references import as_name
from sonder.notes.schemas import Frozen
from sonder.notes.tables import ObjectRow, PassageRow
from sonder.notes.type_tables import NoteTypeRow


class RecentNote(Frozen):
    note_id: UUID
    name: str
    # The paragraph with words after the first. Empty if there is none.
    preview: str
    type_name: str | None
    # The day it is the journal page of. Empty for any other note.
    journal_day: date | None
    edited_at: datetime


class TodaysPage(Frozen):
    day: date
    # Empty if the page has not been made yet.
    note_id: UUID | None


class RecentNotes:
    """The owner's notes. Another account's notes are not there."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._accounts = Accounts(database)

    async def todays_page(self, owner: AccountId, moment: datetime) -> TodaysPage:
        """The date in the owner's saved time zone, and its page if there is one."""
        time_zone = (await self._accounts.preferences(owner)).time_zone
        if time_zone is None:
            raise NoTimeZoneError(owner)
        day = day_in(time_zone, moment)
        async with self._database.transaction() as session:
            note_id = await daily_repository.note_of(session, owner, day)
        return TodaysPage(day=day, note_id=note_id)

    async def latest(self, owner: AccountId, limit: int) -> tuple[RecentNote, ...]:
        """The notes and journal pages edited last, newest first.

        Leaves out the Inbox, and notes with no words in them.
        """
        edit = last_edit(ObjectRow.id)
        unsorted = exists(
            select(InboxNoteRow.note_id).where(
                InboxNoteRow.owner_id == owner, InboxNoteRow.note_id == ObjectRow.id
            )
        )
        has_words = exists(
            select(PassageRow.id).where(
                PassageRow.object_id == ObjectRow.id,
                PassageRow.position.is_not(None),
                func.btrim(PassageRow.text, " \t\n") != "",
            )
        )
        query = (
            select(ObjectRow.id, NoteTypeRow.name, DailyPageRow.day, edit.c.edited_at)
            .select_from(ObjectRow)
            .join(edit, true())
            .outerjoin(
                NoteTypeRow,
                (NoteTypeRow.id == ObjectRow.type_id) & (NoteTypeRow.owner_id == owner),
            )
            .outerjoin(
                DailyPageRow,
                (DailyPageRow.note_id == ObjectRow.id)
                & (DailyPageRow.owner_id == owner),
            )
            .where(ObjectRow.owner_id == owner, ~unsorted, has_words)
            .order_by(edit.c.edited_at.desc(), ObjectRow.id)
            .limit(limit)
        )
        async with self._database.transaction() as session:
            rows = (await session.execute(query)).all()
            ids = [row[0] for row in rows]
            lines = await list_repository.first_lines(session, owner, ids)
        words = {note_id: _first_two(lines.get(note_id, [])) for note_id in ids}
        return tuple(
            RecentNote(
                note_id=note_id,
                name=words[note_id][0],
                preview=words[note_id][1],
                type_name=type_name,
                journal_day=day,
                edited_at=edited_at,
            )
            for note_id, type_name, day, edited_at in rows
        )


def _first_two(lines: list[str]) -> tuple[str, str]:
    first, second = [*(as_name(line) for line in lines), "", ""][:2]
    return first, second
