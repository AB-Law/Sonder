"""The public side of reading the kept numbers of many notes at once."""

from collections.abc import Collection
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.search.embedding_tables import PassageEmbeddingRow


@dataclass(frozen=True)
class KeptMeaning:
    """One paragraph's numbers, and the model that made them."""

    note_id: UUID
    passage_id: UUID
    model: str
    numbers: tuple[float, ...]


class NoteMeanings:
    """See meanings.md for the rules whoever searches these must follow."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def of_notes(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> list[KeptMeaning]:
        row = PassageEmbeddingRow
        query = select(row.note_id, row.passage_id, row.model, row.embedding).where(
            row.owner_id == owner, row.note_id.in_(note_ids)
        )
        async with self._database.transaction() as session:
            rows = await session.execute(query)
            return [
                KeptMeaning(note_id, passage_id, model, numbers)
                for note_id, passage_id, model, numbers in rows
            ]
