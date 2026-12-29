"""Keeps the numbers that stand for what each paragraph of a note means."""

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import Embeddings
from sonder.database.service import Database
from sonder.search.embedding_tables import PassageEmbeddingRow


class Meanings:
    """Every method takes the owner, and sees only that account's notes."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def replace_in(
        self,
        session: AsyncSession,
        owner: AccountId,
        note_id: UUID,
        made: Embeddings | None,
    ) -> None:
        """Keep these numbers for the note, and no others. None keeps none."""
        await self.forget_in(session, owner, note_id)
        if made is None:
            return
        session.add_all(
            PassageEmbeddingRow(
                note_id=note_id,
                passage_id=passage_id,
                owner_id=owner,
                model=made.model,
                embedding=numbers,
            )
            for (of_note, passage_id), numbers in made.vectors.items()
            if of_note == note_id
        )

    async def forget_in(
        self, session: AsyncSession, owner: AccountId, note_id: UUID
    ) -> None:
        await session.execute(
            delete(PassageEmbeddingRow).where(
                PassageEmbeddingRow.owner_id == owner,
                PassageEmbeddingRow.note_id == note_id,
            )
        )

    async def of_note(
        self, owner: AccountId, note_id: UUID
    ) -> dict[UUID, tuple[float, ...]]:
        """The numbers kept for each paragraph of the note."""
        query = select(
            PassageEmbeddingRow.passage_id, PassageEmbeddingRow.embedding
        ).where(
            PassageEmbeddingRow.owner_id == owner,
            PassageEmbeddingRow.note_id == note_id,
        )
        async with self._database.transaction() as session:
            rows = await session.execute(query)
            return {passage_id: numbers for passage_id, numbers in rows}

    async def made_by_another_model(
        self, owner: AccountId, model: str
    ) -> frozenset[UUID]:
        """The notes that have numbers from a model other than this one."""
        query = select(PassageEmbeddingRow.note_id).where(
            PassageEmbeddingRow.owner_id == owner,
            PassageEmbeddingRow.model != model,
        )
        async with self._database.transaction() as session:
            return frozenset(await session.scalars(query))
