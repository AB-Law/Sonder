"""The AI task that keeps what each paragraph of a note means, as numbers."""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import (
    EMBEDDING_MODEL,
    AccountModels,
    AiRequest,
    Embeddings,
)
from sonder.database.service import Database
from sonder.extraction.schemas import Store
from sonder.extraction.sendable import sendable
from sonder.notes.service import Note, NoteReferences
from sonder.search.service import Meanings

TASK = "embed_note"


class EmbedNote:
    """A `CopyTask`. The gateway decides which model each paragraph goes to."""

    def __init__(self, database: Database, models: AccountModels) -> None:
        self._references = NoteReferences(database)
        self._models = models
        self._meanings = Meanings(database)

    @property
    def name(self) -> str:
        return TASK

    async def read(self, owner: AccountId, note: Note) -> Store:
        note_id = note.version.note_id
        made = await self._embed(owner, note)

        async def store(session: AsyncSession) -> None:
            await self._meanings.replace_in(session, owner, note_id, made)

        return store

    async def withdraw(
        self, session: AsyncSession, owner: AccountId, note_id: UUID
    ) -> None:
        await self._meanings.forget_in(session, owner, note_id)

    async def outdated(self, owner: AccountId) -> Collection[UUID]:
        searcher = await self._models.cloud.searcher(owner)
        cloud = "" if searcher is None else searcher.model
        return await self._meanings.made_by_another_model(owner, EMBEDDING_MODEL, cloud)

    async def _embed(self, owner: AccountId, note: Note) -> tuple[Embeddings, ...]:
        """Empty if the note has no words an AI may be given."""
        note_id = note.version.note_id
        paragraphs = await sendable(self._references, owner, note_id, note.paragraphs)
        if not paragraphs:
            return ()
        passages = tuple((note_id, p.id) for p in paragraphs)
        gateway = await self._models.gateway(owner)
        return await gateway.embed(owner, AiRequest(task=TASK, passages=passages))
