"""The list of the owner's notes a page at a time, and lines about chosen ones."""

from collections.abc import Sequence
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes import list_repository
from sonder.notes.list_repository import ListRow
from sonder.notes.list_schemas import (
    Cursor,
    ListedNote,
    ListOrder,
    ListQuery,
    NotePage,
    NoteSummary,
)
from sonder.notes.references import as_name


class NoteList:
    """The owner's notes. Another account's notes are not there."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def summaries(
        self, owner: AccountId, note_ids: Sequence[UUID]
    ) -> dict[UUID, NoteSummary]:
        """The type and first lines of each of these notes that exists."""
        async with self._database.transaction() as session:
            types = await list_repository.types_of(session, owner, note_ids)
            lines = await list_repository.first_lines(session, owner, note_ids)
        return {
            note_id: _summary(type_id, lines.get(note_id, []))
            for note_id, type_id in types.items()
        }

    async def page(self, owner: AccountId, query: ListQuery) -> NotePage:
        """Every note but the journal pages and the Inbox."""
        async with self._database.transaction() as session:
            rows = await list_repository.rows_after(session, owner, query)
            shown = rows[: query.limit]
            ids = [row.note_id for row in shown]
            lines = await list_repository.first_lines(session, owner, ids)
            labels = await list_repository.labels_of(session, owner, ids)
        notes = tuple(
            _listed(row, lines.get(row.note_id, []), labels.get(row.note_id, []))
            for row in shown
        )
        more = len(rows) > len(shown)
        return NotePage(
            notes=notes, next=_cursor(query.order, shown[-1]) if more else None
        )


def _name_and_preview(lines: list[str]) -> tuple[str, str]:
    name, preview = [*(as_name(line) for line in lines), "", ""][:2]
    return name, preview


def _summary(type_id: UUID | None, lines: list[str]) -> NoteSummary:
    name, preview = _name_and_preview(lines)
    return NoteSummary(type_id=type_id, name=name, preview=preview)


def _listed(row: ListRow, lines: list[str], labels: list[str]) -> ListedNote:
    name, preview = _name_and_preview(lines)
    return ListedNote(
        id=row.note_id,
        name=name,
        preview=preview,
        type_name=row.type_name,
        labels=tuple(labels),
        edited_at=row.edited_at,
    )


def _cursor(order: ListOrder, row: ListRow) -> str:
    if order is ListOrder.RECENT:
        return Cursor(note_id=row.note_id, edited_at=row.edited_at).encoded()
    return Cursor(note_id=row.note_id, title=row.title).encoded()
