"""Ranks the owner's paragraphs by how close their meaning is to some numbers."""

from collections.abc import Sequence
from itertools import chain, zip_longest

from sqlalchemy import Float, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import QueryEmbedding, least_similarity
from sonder.database.service import Database
from sonder.notes.service import ParagraphKey
from sonder.search.embedding_tables import PassageEmbeddingRow


async def nearest(
    database: Database, owner: AccountId, wanted: Sequence[QueryEmbedding]
) -> tuple[ParagraphKey, ...]:
    """Closest first. Only numbers made by the same model are compared.

    Two models' scores cannot be compared, so their lists take turns. A paragraph
    has numbers from one model only, so none is listed twice.
    """
    async with database.transaction() as session:
        ranked = [await _of_model(session, owner, one) for one in wanted]
    turns = chain.from_iterable(zip_longest(*ranked))
    return tuple(key for key in turns if key is not None)


async def _of_model(
    session: AsyncSession, owner: AccountId, wanted: QueryEmbedding
) -> list[ParagraphKey]:
    # pgvector's <=> is the cosine distance: 1 minus the similarity.
    distance = PassageEmbeddingRow.embedding.op("<=>", return_type=Float())(
        wanted.vector
    )
    query = (
        select(PassageEmbeddingRow.note_id, PassageEmbeddingRow.passage_id)
        .where(
            PassageEmbeddingRow.owner_id == owner,
            PassageEmbeddingRow.model == wanted.model,
            distance <= 1 - least_similarity(wanted.model),
        )
        .order_by(distance, PassageEmbeddingRow.note_id)
    )
    rows = await session.execute(query)
    return [(note_id, passage_id) for note_id, passage_id in rows]
