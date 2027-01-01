"""Finds the owner's notes by the words in their paragraphs.

The words can be in different paragraphs of a note. A quoted phrase has to be in
one. Each note is listed once, with its most relevant paragraph: the one with the
most of the words.
"""

import unicodedata
from collections.abc import Iterable
from datetime import datetime
from functools import reduce
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from sqlalchemy import (
    CTE,
    ColumnElement,
    Integer,
    Select,
    String,
    Subquery,
    UnaryExpression,
    and_,
    func,
    literal,
    literal_column,
    not_,
    or_,
    select,
    true,
)
from sqlalchemy.dialects.postgresql import distinct_on

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes.last_edit import last_edit
from sonder.notes.query_terms import Terms, terms_of
from sonder.notes.references import first_words
from sonder.notes.tables import SEARCHED_CHARACTERS, ObjectRow, PassageRow
from sonder.notes.type_tables import NoteTypeRow

_SIMPLE = literal_column("'simple'::regconfig", type_=String())
# A shorter word would match too much as a beginning.
_LEAST_BEGINNING = 3
# The snippet is plain text, with no marks around the words found.
_SNIPPET_OPTIONS = 'StartSel="", StopSel=""'


class TextQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    # Read by query_terms.py.
    words: str
    type_id: UUID | None
    edited_from: datetime | None
    edited_before: datetime | None
    limit: int


class TextMatch(BaseModel):
    model_config = ConfigDict(frozen=True)

    note_id: UUID
    name: str
    paragraph_id: UUID
    snippet: str
    # Empty for a note without a type.
    type_name: str | None
    edited_at: datetime


class NoteTextSearch:
    """Searches the notes as they read now. Removed paragraphs do not count."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def matches(
        self, owner: AccountId, query: TextQuery
    ) -> tuple[TextMatch, ...]:
        """Notes with more of the words in one paragraph first, then the newest."""
        choices = terms_of(query.words)
        if not choices:
            return ()
        async with self._database.transaction() as session:
            rows = (await session.execute(_statement(owner, query, choices))).all()
            names = await first_words(session, owner, [row[0] for row in rows])
        return tuple(
            TextMatch(
                note_id=note_id,
                name=names.get(note_id, ""),
                paragraph_id=paragraph_id,
                snippet=snippet,
                type_name=type_name,
                edited_at=edited_at,
            )
            for note_id, paragraph_id, type_name, edited_at, snippet in rows
        )


def _filters(owner: AccountId, query: TextQuery) -> list[ColumnElement[bool]]:
    filters = [ObjectRow.owner_id == owner, PassageRow.position.is_not(None)]
    if query.type_id is not None:
        filters.append(ObjectRow.type_id == query.type_id)
    return filters


def _as_query(term: str) -> ColumnElement[str]:
    return func.websearch_to_tsquery(_SIMPLE, term, type_=String())


def _is_one_word(term: str) -> bool:
    """Letters, their marks and digits only, in any language."""
    return all(unicodedata.category(letter)[0] in "LMN" for letter in term)


def _as_wanted(term: str) -> ColumnElement[str]:
    """A word you want also finds the words that begin with it."""
    if len(term) >= _LEAST_BEGINNING and _is_one_word(term):
        return func.to_tsquery(_SIMPLE, f"{term}:*", type_=String())
    return _as_query(term)


def _matching(query: ColumnElement[str]) -> ColumnElement[bool]:
    return PassageRow.search_words.bool_op("@@")(query)


def _satisfies(
    terms: Terms, has: dict[str, ColumnElement[bool]]
) -> ColumnElement[bool]:
    """Whether a note, as the group of its paragraphs, has what was asked for."""
    # A term with no words in it, such as an emoji, is not asked for.
    wanted = (
        or_(func.numnode(_as_wanted(term)) == 0, func.bool_or(has[term]))
        for term in terms.wanted
    )
    return and_(
        or_(*(func.bool_or(has[term]) for term in terms.wanted)),
        *wanted,
        *(not_(func.bool_or(has[term])) for term in terms.unwanted),
    )


def _any_of(queries: Iterable[ColumnElement[str]]) -> ColumnElement[str]:
    return reduce(lambda left, right: left.op("||")(right), queries)


def _count(matched: Iterable[ColumnElement[bool]]) -> ColumnElement[int]:
    """How many of the words a paragraph has."""
    return reduce(
        lambda total, has: total + func.cast(has, Integer), matched, literal(0)
    )


def _statement(
    owner: AccountId, query: TextQuery, choices: tuple[Terms, ...]
) -> Select[UUID, UUID, str, datetime, str]:
    wanted = tuple(dict.fromkeys(t for choice in choices for t in choice.wanted))
    unwanted = tuple(t for choice in choices for t in choice.unwanted)
    # What is left out is left out as typed: "-art" must not lose "artist".
    asked = {term: _as_query(term) for term in unwanted}
    asked |= {term: _as_wanted(term) for term in wanted}
    top = _top_notes(owner, query, choices, asked)
    return _with_snippets(owner, top, [asked[term] for term in wanted])


def _top_notes(
    owner: AccountId,
    query: TextQuery,
    choices: tuple[Terms, ...],
    asked: dict[str, ColumnElement[str]],
) -> CTE:
    """The notes to return, with what they are ordered by."""
    wanted = dict.fromkeys(t for choice in choices for t in choice.wanted)
    names = {term: f"has_{number}" for number, term in enumerate(asked)}
    # The paragraphs that have any of the terms. Kept small and worked out once,
    # so that grouping them does not have to sort the search words themselves.
    hits = (
        select(
            PassageRow.object_id,
            func.ts_rank(
                PassageRow.search_words, _any_of(asked[term] for term in wanted)
            ).label("rank"),
            *(_matching(asked[term]).label(names[term]) for term in asked),
        )
        .join(ObjectRow, ObjectRow.id == PassageRow.object_id)
        .where(
            _matching(_any_of(asked.values())),
            *_filters(owner, query),
        )
        .cte("hits")
        .prefix_with("MATERIALIZED")
    )
    has: dict[str, ColumnElement[bool]] = {t: hits.c[names[t]] for t in asked}
    found = (
        select(
            hits.c.object_id,
            func.max(_count(has[term] for term in wanted)).label("words"),
            func.max(hits.c.rank).label("rank"),
        )
        .group_by(hits.c.object_id)
        .having(or_(*(_satisfies(choice, has) for choice in choices)))
        .subquery()
    )
    dated = _dated(found, query)
    return select(dated).order_by(*_note_order(dated)).limit(query.limit).cte("top")


def _dated(found: Subquery, query: TextQuery) -> Subquery:
    """Adds when each found note was edited, and keeps those in the dates asked.

    Worked out once for each note that has the words, not for each paragraph.
    """
    edit = last_edit(ObjectRow.id)
    statement = (
        select(found, ObjectRow.type_id, edit.c.edited_at)
        .join(ObjectRow, ObjectRow.id == found.c.object_id)
        .join(edit, true())
    )
    if query.edited_from is not None:
        statement = statement.where(edit.c.edited_at >= query.edited_from)
    if query.edited_before is not None:
        statement = statement.where(edit.c.edited_at < query.edited_before)
    return statement.subquery()


def _note_order(notes: Subquery | CTE) -> tuple[UnaryExpression[object], ...]:
    columns = notes.c
    return (
        columns.words.desc(),
        columns.rank.desc(),
        columns.edited_at.desc(),
        columns.object_id.asc(),
    )


def _with_snippets(
    owner: AccountId, top: CTE, queries: list[ColumnElement[str]]
) -> Select[UUID, UUID, str, datetime, str]:
    """Picks each note's paragraph. Only the returned notes are read for this."""
    wanted = _any_of(queries)
    best_first = (
        _count(_matching(query) for query in queries).desc(),
        func.ts_rank(PassageRow.search_words, wanted).desc(),
        PassageRow.position,
    )
    best = (
        select(PassageRow.object_id, PassageRow.id, PassageRow.text)
        .join(top, top.c.object_id == PassageRow.object_id)
        # No word filter here, so the database reads these notes only. A paragraph
        # with a word still comes first.
        .where(PassageRow.position.is_not(None))
        .ext(distinct_on(PassageRow.object_id))
        .order_by(PassageRow.object_id, *best_first)
        .subquery()
    )
    snippet = func.ts_headline(
        _SIMPLE,
        func.left(best.c.text, SEARCHED_CHARACTERS),
        wanted,
        _SNIPPET_OPTIONS,
        type_=PassageRow.text.type,
    )
    return (
        select(
            top.c.object_id,
            best.c.id,
            NoteTypeRow.name,
            top.c.edited_at,
            snippet.label("snippet"),
        )
        .join(best, best.c.object_id == top.c.object_id)
        .outerjoin(
            NoteTypeRow,
            (NoteTypeRow.id == top.c.type_id) & (NoteTypeRow.owner_id == owner),
        )
        .order_by(*_note_order(top))
    )
