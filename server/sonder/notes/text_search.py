"""Finds the owner's notes by the words in their paragraphs.

The words must all be in the same paragraph. Each note is listed once, with the
paragraph that matches best.
"""

import unicodedata
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from sqlalchemy import (
    ColumnElement,
    Select,
    String,
    and_,
    func,
    literal_column,
    select,
)
from sqlalchemy.dialects.postgresql import distinct_on

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes.references import first_words
from sonder.notes.tables import SEARCHED_CHARACTERS, ObjectRow, PassageRow

_SIMPLE = literal_column("'simple'::regconfig", type_=String())
# The snippet is plain text, with no marks around the words found.
_SNIPPET_OPTIONS = 'StartSel="", StopSel=""'


class TextQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    # Read like a web search: "a phrase" in quotes, -word to leave out, or.
    words: str
    type_id: UUID | None
    created_from: datetime | None
    created_before: datetime | None
    limit: int


class TextMatch(BaseModel):
    model_config = ConfigDict(frozen=True)

    note_id: UUID
    name: str
    paragraph_id: UUID
    snippet: str
    created_at: datetime


class NoteTextSearch:
    """Searches the notes as they read now. Removed paragraphs do not count."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def matches(
        self, owner: AccountId, query: TextQuery
    ) -> tuple[TextMatch, ...]:
        """The best matches first, then the newest notes."""
        async with self._database.transaction() as session:
            rows = (await session.execute(_statement(owner, query))).all()
            names = await first_words(session, owner, [row[0] for row in rows])
        return tuple(
            TextMatch(
                note_id=note_id,
                name=names.get(note_id, ""),
                paragraph_id=paragraph_id,
                snippet=snippet,
                created_at=created_at,
            )
            for note_id, paragraph_id, created_at, snippet in rows
        )


def _filters(owner: AccountId, query: TextQuery) -> list[ColumnElement[bool]]:
    filters = [ObjectRow.owner_id == owner, PassageRow.position.is_not(None)]
    if query.type_id is not None:
        filters.append(ObjectRow.type_id == query.type_id)
    if query.created_from is not None:
        filters.append(ObjectRow.created_at >= query.created_from)
    if query.created_before is not None:
        filters.append(ObjectRow.created_at < query.created_before)
    return filters


def _statement(owner: AccountId, query: TextQuery) -> Select[UUID, UUID, datetime, str]:
    wanted = func.websearch_to_tsquery(
        _SIMPLE, unicodedata.normalize("NFC", query.words)
    )
    rank = func.ts_rank(PassageRow.search_words, wanted)
    best = (
        select(
            PassageRow.object_id,
            PassageRow.id,
            ObjectRow.created_at,
            rank.label("rank"),
        )
        .join(ObjectRow, ObjectRow.id == PassageRow.object_id)
        .where(PassageRow.search_words.bool_op("@@")(wanted), *_filters(owner, query))
        .ext(distinct_on(PassageRow.object_id))
        .order_by(PassageRow.object_id, rank.desc(), PassageRow.position)
        .subquery()
    )
    order = (best.c.rank.desc(), best.c.created_at.desc(), best.c.object_id)
    top = select(best).order_by(*order).limit(query.limit).subquery()
    # Text is read and snippets are made only for the notes that are returned.
    snippet = func.ts_headline(
        _SIMPLE,
        func.left(PassageRow.text, SEARCHED_CHARACTERS),
        wanted,
        _SNIPPET_OPTIONS,
        type_=PassageRow.text.type,
    )
    same = and_(PassageRow.object_id == top.c.object_id, PassageRow.id == top.c.id)
    return (
        select(top.c.object_id, top.c.id, top.c.created_at, snippet.label("snippet"))
        .join(PassageRow, same)
        .order_by(top.c.rank.desc(), top.c.created_at.desc(), top.c.object_id)
    )
