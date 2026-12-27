"""The list of the owner's notes, a page at a time."""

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
)
from sonder.notes.references import as_name


class NoteList:
    """Every note but the journal pages. Another account's notes are not there."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def page(self, owner: AccountId, query: ListQuery) -> NotePage:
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


def _listed(row: ListRow, lines: list[str], labels: list[str]) -> ListedNote:
    name, preview = [*(as_name(line) for line in lines), "", ""][:2]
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
