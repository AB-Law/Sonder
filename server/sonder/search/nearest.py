"""Ranks the owner's paragraphs by how close their meaning is to some numbers."""

from sqlalchemy import Float, select

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import QueryEmbedding
from sonder.database.service import Database
from sonder.notes.service import ParagraphKey
from sonder.search.embedding_tables import PassageEmbeddingRow


async def nearest(
    database: Database, owner: AccountId, wanted: QueryEmbedding, least: float
) -> tuple[ParagraphKey, ...]:
    """Closest first. Only numbers made by the same model are compared.

    `least` is the lowest cosine similarity that counts, where 1 is the same.
    """
    # pgvector's <=> is the cosine distance: 1 minus the similarity.
    distance = PassageEmbeddingRow.embedding.op("<=>", return_type=Float())(
        wanted.vector
    )
    query = (
        select(PassageEmbeddingRow.note_id, PassageEmbeddingRow.passage_id)
        .where(
            PassageEmbeddingRow.owner_id == owner,
            PassageEmbeddingRow.model == wanted.model,
            distance <= 1 - least,
        )
        .order_by(distance, PassageEmbeddingRow.note_id)
    )
    async with database.transaction() as session:
        rows = await session.execute(query)
        return tuple((note_id, passage_id) for note_id, passage_id in rows)
