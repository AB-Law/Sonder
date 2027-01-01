"""Keeps the numbers that stand for what each paragraph of a note means."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import Embeddings
from sonder.database.service import Database
from sonder.notes.service import NoteReferences, PrivacyLevel
from sonder.search.embedding_tables import PassageEmbeddingRow


class Meanings:
    """Every method takes the owner, and sees only that account's notes."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._references = NoteReferences(database)

    async def replace_in(
        self,
        session: AsyncSession,
        owner: AccountId,
        note_id: UUID,
        made: Sequence[Embeddings],
    ) -> None:
        """Keep these numbers for the note, and no others."""
        await self.forget_in(session, owner, note_id)
        session.add_all(
            PassageEmbeddingRow(
                note_id=note_id,
                passage_id=passage_id,
                owner_id=owner,
                model=one.model,
                embedding=numbers,
            )
            for one in made
            for (of_note, passage_id), numbers in one.vectors.items()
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
        self, owner: AccountId, local: str, cloud: str = ""
    ) -> frozenset[UUID]:
        """The notes with numbers that another model should now make.

        With a `cloud` model, that includes those made at home for paragraphs a
        cloud may read.
        """
        row = PassageEmbeddingRow
        others = select(row.note_id).where(
            row.owner_id == owner, row.model.not_in([local, cloud or local])
        )
        at_home = select(row.note_id, row.passage_id).where(
            row.owner_id == owner, row.model == local
        )
        async with self._database.transaction() as session:
            found = set(await session.scalars(others))
            keys = [(note, passage) for note, passage in await session.execute(at_home)]
        if cloud:
            levels = await self._references.paragraph_privacy(owner, keys)
            found |= {
                key[0] for key in keys if levels.get(key) is PrivacyLevel.CLOUD_ALLOWED
            }
        return frozenset(found)
