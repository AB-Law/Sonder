"""The queries behind the list of notes. Every one is limited to one owner.

The order and the filters are worked out over all of the owner's notes, and the
words shown are read for one page only.
"""

import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    ColumnElement,
    Select,
    String,
    exists,
    func,
    literal,
    literal_column,
    select,
    true,
    tuple_,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.selectable import LateralFromClause

from sonder.accounts.service import AccountId
from sonder.notes.daily_tables import DailyPageRow
from sonder.notes.group_schemas import GroupKind
from sonder.notes.group_tables import GroupMemberRow, GroupRow
from sonder.notes.inbox_tables import InboxNoteRow
from sonder.notes.last_edit import last_edit
from sonder.notes.list_schemas import (
    Cursor,
    InvalidCursorError,
    ListOrder,
    ListQuery,
)
from sonder.notes.references import NAME_LENGTH
from sonder.notes.tables import ObjectRow, PassageRow
from sonder.notes.type_tables import NoteTypeRow

# The most of one paragraph that is read to show a line of it.
_READ_CHARACTERS = 1000
_BLANKS = " \t\n"

_LINES_SHOWN = 2

# The columns of ListRow.
_Notes = Select[UUID, str, datetime, str]


@dataclass(frozen=True)
class ListRow:
    note_id: UUID
    type_name: str | None
    edited_at: datetime
    # What a note is ordered by, when ordering by title. Otherwise empty.
    title: str


def _has_words() -> ColumnElement[bool]:
    return func.btrim(PassageRow.text, _BLANKS) != ""


def _first_name() -> Select[str]:
    """A note's name in lower case: what it is ordered and found by."""
    name = func.left(func.ltrim(PassageRow.text, _BLANKS), NAME_LENGTH)
    key = func.lower(func.normalize(name, literal_column("NFC")), type_=String())
    return (
        select(key.label("key"))
        .where(
            PassageRow.object_id == ObjectRow.id,
            PassageRow.position.is_not(None),
            _has_words(),
        )
        .order_by(PassageRow.position)
        .limit(1)
    )


def _title() -> LateralFromClause:
    return _first_name().lateral("title")


def named(words: str) -> ColumnElement[bool]:
    """Notes whose name holds these letters, ignoring capitals."""
    needle = unicodedata.normalize("NFC", " ".join(words.split())).lower()
    name = _first_name().correlate(ObjectRow).scalar_subquery()
    return name.contains(needle, autoescape=True)


def in_group(owner: AccountId, kind: GroupKind, group_id: UUID) -> ColumnElement[bool]:
    return exists(
        select(GroupMemberRow.object_id)
        .join(GroupRow, GroupRow.id == GroupMemberRow.group_id)
        .where(
            GroupMemberRow.owner_id == owner,
            GroupMemberRow.group_id == group_id,
            GroupMemberRow.object_id == ObjectRow.id,
            GroupRow.kind == kind.value,
        )
    )


def _among(query: ListQuery) -> list[ColumnElement[bool]]:
    only = [] if query.only_ids is None else [ObjectRow.id.in_(query.only_ids)]
    return [*only, ObjectRow.id.not_in(query.without_ids)]


def _filters(owner: AccountId, query: ListQuery) -> list[ColumnElement[bool]]:
    journal = exists(
        select(DailyPageRow.note_id).where(
            DailyPageRow.owner_id == owner, DailyPageRow.note_id == ObjectRow.id
        )
    )
    unsorted = exists(
        select(InboxNoteRow.note_id).where(
            InboxNoteRow.owner_id == owner, InboxNoteRow.note_id == ObjectRow.id
        )
    )
    filters = [ObjectRow.owner_id == owner, ~journal, ~unsorted, *_among(query)]
    if query.world_id is not None:
        filters.append(ObjectRow.world_id == query.world_id)
    if query.name:
        filters.append(named(query.name))
    if query.untyped:
        filters.append(ObjectRow.type_id.is_(None))
    if query.type_id is not None:
        filters.append(ObjectRow.type_id == query.type_id)
    if query.label_id is not None:
        filters.append(in_group(owner, GroupKind.TAG, query.label_id))
    if query.collection_id is not None:
        filters.append(in_group(owner, GroupKind.COLLECTION, query.collection_id))
    return filters


def _notes(
    owner: AccountId, query: ListQuery, edit: LateralFromClause, key: ColumnElement[str]
) -> _Notes:
    return (
        select(
            ObjectRow.id,
            NoteTypeRow.name,
            edit.c["edited_at"],
            key.label("key"),
        )
        .select_from(ObjectRow)
        .join(edit, true())
        .outerjoin(
            NoteTypeRow,
            (NoteTypeRow.id == ObjectRow.type_id) & (NoteTypeRow.owner_id == owner),
        )
        .where(*_filters(owner, query))
    )


def _recent(owner: AccountId, query: ListQuery, after: Cursor | None) -> _Notes:
    edit = last_edit(ObjectRow.id)
    statement = _notes(owner, query, edit, literal("", String()))
    if after is not None:
        if after.edited_at is None:
            raise InvalidCursorError
        last = tuple_(literal(after.edited_at), literal(after.note_id))
        statement = statement.where(tuple_(edit.c.edited_at, ObjectRow.id) < last)
    return statement.order_by(edit.c.edited_at.desc(), ObjectRow.id.desc())


def _by_title(owner: AccountId, query: ListQuery, after: Cursor | None) -> _Notes:
    title = _title()
    key = func.coalesce(title.c.key, "", type_=String())
    # Notes with no words have no title to order by, so they come last.
    untitled = key == ""
    edit = last_edit(ObjectRow.id)
    statement = _notes(owner, query, edit, key).outerjoin(title, true())
    if after is not None:
        if after.title is None:
            raise InvalidCursorError
        last = tuple_(
            literal(after.title == ""), literal(after.title), literal(after.note_id)
        )
        statement = statement.where(tuple_(untitled, key, ObjectRow.id) > last)
    return statement.order_by(untitled, key, ObjectRow.id)


async def rows_after(
    session: AsyncSession, owner: AccountId, query: ListQuery
) -> Sequence[ListRow]:
    """One more than the page holds, if there are that many."""
    after = None if query.after is None else Cursor.decoded(query.after)
    ordered = _recent if query.order is ListOrder.RECENT else _by_title
    statement = ordered(owner, query, after).limit(query.limit + 1)
    rows = await session.execute(statement)
    return [ListRow(*row) for row in rows]


async def first_lines(
    session: AsyncSession, owner: AccountId, note_ids: Sequence[UUID]
) -> dict[UUID, list[str]]:
    """The first two paragraphs with words of each of these notes."""
    place = func.row_number().over(
        partition_by=PassageRow.object_id, order_by=PassageRow.position
    )
    numbered = (
        select(
            PassageRow.object_id,
            func.left(PassageRow.text, _READ_CHARACTERS).label("words"),
            place.label("place"),
        )
        .join(ObjectRow, ObjectRow.id == PassageRow.object_id)
        .where(
            ObjectRow.owner_id == owner,
            PassageRow.object_id.in_(note_ids),
            PassageRow.position.is_not(None),
            _has_words(),
        )
        .subquery()
    )
    rows = await session.execute(
        select(numbered.c.object_id, numbered.c.words)
        .where(numbered.c.place <= _LINES_SHOWN)
        .order_by(numbered.c.object_id, numbered.c.place)
    )
    lines: dict[UUID, list[str]] = {}
    for note_id, words in rows:
        lines.setdefault(note_id, []).append(words)
    return lines


async def types_of(
    session: AsyncSession, owner: AccountId, note_ids: Sequence[UUID]
) -> dict[UUID, UUID | None]:
    """The type of each of these notes that exists."""
    rows = await session.execute(
        select(ObjectRow.id, ObjectRow.type_id).where(
            ObjectRow.owner_id == owner, ObjectRow.id.in_(note_ids)
        )
    )
    return {note_id: type_id for note_id, type_id in rows}


async def labels_of(
    session: AsyncSession, owner: AccountId, note_ids: Sequence[UUID]
) -> dict[UUID, list[str]]:
    """The names of each note's tags, in name order."""
    rows = await session.execute(
        select(GroupMemberRow.object_id, GroupRow.name)
        .join(GroupRow, GroupRow.id == GroupMemberRow.group_id)
        .where(
            GroupMemberRow.owner_id == owner,
            GroupMemberRow.object_id.in_(note_ids),
            GroupRow.kind == GroupKind.TAG.value,
        )
        .order_by(GroupRow.name_key)
    )
    labels: dict[UUID, list[str]] = {}
    for note_id, name in rows:
        labels.setdefault(note_id, []).append(name)
    return labels
