"""Reads the notes for a question: which paragraphs hold its words, and theirs.

Search asks here because only notes reads note tables. See search/questions.md.
"""

from collections.abc import Collection
from functools import reduce
from uuid import UUID

from sqlalchemy import (
    ColumnElement,
    Integer,
    String,
    func,
    literal,
    literal_column,
    select,
)
from sqlalchemy.dialects.postgresql import distinct_on

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes.paragraph_reading import ReadableParagraph, readable_paragraphs
from sonder.notes.privacy_levels import ParagraphKey
from sonder.notes.privacy_rules import strictest
from sonder.notes.privacy_schemas import PrivacyLevel
from sonder.notes.references import as_name
from sonder.notes.schemas import Frozen
from sonder.notes.tables import ObjectRow, PassageRow

_SIMPLE = literal_column("'simple'::regconfig", type_=String())


class NotedParagraph(Frozen):
    """A paragraph, the name of its note, and who may read the two together."""

    note_name: str
    text: str
    level: PrivacyLevel


class QuestionReading:
    """Every method takes the owner, and sees only that account's notes."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def words_of(self, question: str) -> tuple[str, ...]:
        """The words of a question, split and lowered as stored paragraphs are."""
        words = func.tsvector_to_array(func.to_tsvector(_SIMPLE, question))
        async with self._database.transaction() as session:
            return tuple(await session.scalar(select(words)) or ())

    async def paragraphs_with(
        self, owner: AccountId, world_id: UUID, words: Collection[str], limit: int
    ) -> tuple[ParagraphKey, ...]:
        """Those with any of the words, in one world. More of the words first."""
        if not words:
            return ()
        queries = [func.plainto_tsquery(_SIMPLE, w, type_=String()) for w in words]
        any_word = reduce(lambda left, right: left.op("||")(right), queries)
        found = PassageRow.search_words.bool_op("@@")
        count: ColumnElement[int] = reduce(
            lambda total, query: total + func.cast(found(query), Integer),
            queries,
            literal(0),
        )
        statement = (
            select(PassageRow.object_id, PassageRow.id)
            .join(ObjectRow, ObjectRow.id == PassageRow.object_id)
            .where(
                ObjectRow.owner_id == owner,
                ObjectRow.world_id == world_id,
                PassageRow.position.is_not(None),
                found(any_word),
            )
            .order_by(
                count.desc(),
                func.ts_rank(PassageRow.search_words, any_word).desc(),
                PassageRow.object_id,
                PassageRow.position,
            )
            .limit(limit)
        )
        async with self._database.transaction() as session:
            rows = await session.execute(statement)
            return tuple((note_id, key) for note_id, key in rows)

    async def read(
        self, owner: AccountId, keys: Collection[ParagraphKey]
    ) -> dict[ParagraphKey, NotedParagraph]:
        """Each paragraph still in its note. "No AI" ones are left out.

        A note's name is one of its paragraphs, so its privacy counts too: a name
        marked "no AI" is left empty, and a private one makes the pair private.
        """
        names = await self._name_keys(owner, {note_id for note_id, _ in keys})
        wanted = set(keys) | set(names.values())
        readable = await readable_paragraphs(self._database, owner, wanted)
        return {
            key: _noted(paragraph, readable.get(names.get(key[0], key)))
            for key in keys
            if (paragraph := readable.get(key))
            and paragraph.level is not PrivacyLevel.NO_AI
        }

    async def _name_keys(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> dict[UUID, ParagraphKey]:
        """The paragraph that names each note: its first with words."""
        statement = (
            select(PassageRow.object_id, PassageRow.id)
            .join(ObjectRow, ObjectRow.id == PassageRow.object_id)
            .where(
                ObjectRow.owner_id == owner,
                PassageRow.object_id.in_(note_ids),
                PassageRow.position.is_not(None),
                func.btrim(PassageRow.text, " \t\n") != "",
            )
            .ext(distinct_on(PassageRow.object_id))
            .order_by(PassageRow.object_id, PassageRow.position)
        )
        async with self._database.transaction() as session:
            rows = await session.execute(statement)
            return {note_id: (note_id, key) for note_id, key in rows}


def _noted(
    paragraph: ReadableParagraph, name: ReadableParagraph | None
) -> NotedParagraph:
    if name is None or name.level is PrivacyLevel.NO_AI:
        return NotedParagraph(note_name="", text=paragraph.text, level=paragraph.level)
    return NotedParagraph(
        note_name=as_name(name.text),
        text=paragraph.text,
        level=strictest((paragraph.level, name.level)),
    )
