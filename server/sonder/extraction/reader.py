"""Asks the AI gateway what one note holds."""

from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AiGateway, AiRequest, InvalidAnswerError
from sonder.database.service import Database
from sonder.extraction.answers import NoteReading
from sonder.extraction.findings import Findings, NoteChangedError
from sonder.extraction.quotes import kept
from sonder.notes.service import (
    NoteReferences,
    Notes,
    Paragraph,
    PrivacyLevel,
)

TASK = "read_note"


class NoteReader:
    """Reads one of the owner's notes and stores nothing."""

    def __init__(self, database: Database, gateway: AiGateway) -> None:
        self._notes = Notes(database)
        self._references = NoteReferences(database)
        self._gateway = gateway

    async def read(self, owner: AccountId, note_id: UUID) -> Findings:
        """Raises NoteNotFoundError, NoteChangedError or a GatewayError."""
        note = await self._notes.latest(owner, note_id)
        paragraphs = await self._readable(owner, note_id, note.paragraphs)
        empty = Findings(note_id=note_id, version_id=note.version.id)
        if not paragraphs:
            return empty
        request = AiRequest(
            task=TASK, passages=tuple((note_id, p.id) for p in paragraphs)
        )
        reading = await self._ask(owner, request)
        # The gateway reads the words itself, so they must not have moved on.
        if (await self._notes.latest(owner, note_id)).version.id != note.version.id:
            raise NoteChangedError
        items, links = kept(reading, paragraphs)
        return empty.model_copy(update={"items": items, "links": links})

    async def _readable(
        self, owner: AccountId, note_id: UUID, paragraphs: tuple[Paragraph, ...]
    ) -> tuple[Paragraph, ...]:
        """Those with words that AI may read. "No AI" ones are never sent."""
        written = [p for p in paragraphs if p.text.strip()]
        levels = await self._references.paragraph_privacy(
            owner, [(note_id, p.id) for p in written]
        )
        return tuple(
            p
            for p in written
            if levels.get((note_id, p.id), PrivacyLevel.NO_AI) != PrivacyLevel.NO_AI
        )

    async def _ask(self, owner: AccountId, request: AiRequest) -> NoteReading:
        """One retry for a broken answer. The gateway records both tries."""
        try:
            return await self._gateway.ask(owner, request, NoteReading)
        except InvalidAnswerError:
            return await self._gateway.ask(owner, request, NoteReading)
