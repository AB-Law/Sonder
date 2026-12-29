"""Describes chosen paragraphs as search results, for search by meaning.

Search picks the paragraphs by its own numbers. Only notes reads note tables, so
it asks here which of them are still there and pass the search's filters.
"""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy import select, true, tuple_

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes.last_edit import last_edit
from sonder.notes.query_terms import terms_of
from sonder.notes.references import ParagraphKey, first_words
from sonder.notes.tables import ObjectRow, PassageRow
from sonder.notes.text_search import TextMatch, TextQuery
from sonder.notes.type_tables import NoteTypeRow

# About as long as the snippet of a match by words.
_SNIPPET_WORDS = 35


def asks_for_exact_words(words: str) -> bool:
    """Whether a "quoted phrase" or a -word was typed, or no word at all."""
    choices = terms_of(words)
    exact = any(
        choice.unwanted or any(term.startswith('"') for term in choice.wanted)
        for choice in choices
    )
    return exact or not any(character.isalnum() for character in words)


async def paragraph_matches(
    database: Database,
    owner: AccountId,
    keys: Collection[ParagraphKey],
    query: TextQuery,
) -> dict[ParagraphKey, TextMatch]:
    """Removed paragraphs, filtered notes and others' notes are left out."""
    if not keys:
        return {}
    edit = last_edit(ObjectRow.id)
    statement = (
        select(
            PassageRow.object_id,
            PassageRow.id,
            PassageRow.text,
            NoteTypeRow.name,
            edit.c.edited_at,
        )
        .join(ObjectRow, ObjectRow.id == PassageRow.object_id)
        .join(edit, true())
        .outerjoin(
            NoteTypeRow,
            (NoteTypeRow.id == ObjectRow.type_id) & (NoteTypeRow.owner_id == owner),
        )
        .where(
            ObjectRow.owner_id == owner,
            PassageRow.position.is_not(None),
            tuple_(PassageRow.object_id, PassageRow.id).in_(list(keys)),
        )
    )
    if query.type_id is not None:
        statement = statement.where(ObjectRow.type_id == query.type_id)
    if query.edited_from is not None:
        statement = statement.where(edit.c.edited_at >= query.edited_from)
    if query.edited_before is not None:
        statement = statement.where(edit.c.edited_at < query.edited_before)
    async with database.transaction() as session:
        rows = (await session.execute(statement)).all()
        note_ids: list[UUID] = list({row[0] for row in rows})
        names = await first_words(session, owner, note_ids)
    return {
        (note_id, paragraph_id): TextMatch(
            note_id=note_id,
            name=names.get(note_id, ""),
            paragraph_id=paragraph_id,
            snippet=_snippet(text),
            type_name=type_name,
            edited_at=edited_at,
        )
        for note_id, paragraph_id, text, type_name, edited_at in rows
    }


def _snippet(text: str) -> str:
    words = text.split()
    if len(words) <= _SNIPPET_WORDS:
        return text
    return " ".join(words[:_SNIPPET_WORDS]) + " …"
