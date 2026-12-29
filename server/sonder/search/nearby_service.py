"""How close the owner's other paragraphs are in meaning to some numbers."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Float, select

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes.service import ParagraphKey
from sonder.search.embedding_tables import PassageEmbeddingRow
from sonder.search.vector import Numbers


@dataclass(frozen=True)
class Near:
    """What to look near, and how many to give."""

    model: str
    numbers: Numbers
    # The note whose own paragraphs are not wanted.
    without: UUID
    limit: int


async def nearby_paragraphs(
    database: Database, owner: AccountId, near: Near
) -> tuple[tuple[ParagraphKey, float], ...]:
    """Each with its cosine similarity, where 1 is the same, closest first.

    Only numbers made by the same model are compared. Privacy is not looked at:
    the caller asks about it.
    """
    # pgvector's <=> is the cosine distance: 1 minus the similarity.
    distance = PassageEmbeddingRow.embedding.op("<=>", return_type=Float())(
        near.numbers
    )
    query = (
        select(PassageEmbeddingRow.note_id, PassageEmbeddingRow.passage_id, distance)
        .where(
            PassageEmbeddingRow.owner_id == owner,
            PassageEmbeddingRow.model == near.model,
            PassageEmbeddingRow.note_id != near.without,
        )
        .order_by(distance, PassageEmbeddingRow.note_id)
        .limit(near.limit)
    )
    async with database.transaction() as session:
        rows = await session.execute(query)
        return tuple(((note, passage), 1 - apart) for note, passage, apart in rows)
