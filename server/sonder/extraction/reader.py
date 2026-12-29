"""Asks the AI gateway what one note holds."""

from uuid import UUID

from pydantic import BaseModel

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AiGateway, AiRequest, InvalidAnswerError
from sonder.database.service import Database
from sonder.extraction.answers import NoteReading, check_of
from sonder.extraction.findings import (
    Findings,
    FoundItem,
    FoundLink,
    ItemType,
    NoteChangedError,
)
from sonder.extraction.quotes import kept
from sonder.extraction.sendable import sendable
from sonder.notes.service import Note, NoteReferences, Notes

TASK = "read_note"
# Asked only when the reading suggests an idea.
CHECK_TASK = "check_ideas"


class NoteReader:
    """Reads one of the owner's notes and stores nothing."""

    def __init__(self, database: Database, gateway: AiGateway) -> None:
        self._notes = Notes(database)
        self._references = NoteReferences(database)
        self._gateway = gateway

    async def read(self, owner: AccountId, note_id: UUID) -> Findings:
        """Raises NoteNotFoundError, NoteChangedError or a GatewayError."""
        note = await self._notes.latest(owner, note_id)
        paragraphs = await sendable(self._references, owner, note_id, note.paragraphs)
        empty = Findings(note_id=note_id, version_id=note.version.id)
        if not paragraphs:
            return empty
        request = AiRequest(
            task=TASK, passages=tuple((note_id, p.id) for p in paragraphs)
        )
        reading = await self._ask(owner, request, NoteReading)
        items, links = kept(reading, paragraphs)
        items, links = await self._checked(owner, note, request, items, links)
        # The gateway reads the words itself, so they must not have moved on.
        await self._unchanged(owner, note)
        return empty.model_copy(update={"items": items, "links": links})

    async def _checked(
        self,
        owner: AccountId,
        note: Note,
        first: AiRequest,
        items: tuple[FoundItem, ...],
        links: tuple[FoundLink, ...],
    ) -> tuple[tuple[FoundItem, ...], tuple[FoundLink, ...]]:
        """A second look that drops weak ideas, and the links that used them."""
        ideas = tuple(item.name for item in items if item.type is ItemType.IDEA)
        if not ideas:
            return items, links
        # The ideas came from these words, so the words must still be the same.
        await self._unchanged(owner, note)
        request = AiRequest(task=CHECK_TASK, passages=first.passages)
        check = await self._ask(owner, request, check_of(ideas))
        keep = {name.strip().casefold() for name in check.keep}
        left = tuple(
            item
            for item in items
            if item.type is not ItemType.IDEA or item.name.casefold() in keep
        )
        ends = {item.name.casefold() for item in left}
        joined = tuple(
            link
            for link in links
            if {link.source.casefold(), link.target.casefold()} <= ends
        )
        return left, joined

    async def _unchanged(self, owner: AccountId, note: Note) -> None:
        latest = await self._notes.latest(owner, note.version.note_id)
        if latest.version.id != note.version.id:
            raise NoteChangedError

    async def _ask[Answer: BaseModel](
        self, owner: AccountId, request: AiRequest, shape: type[Answer]
    ) -> Answer:
        """One retry for a broken answer. The gateway records both tries."""
        try:
            return await self._gateway.ask(owner, request, shape)
        except InvalidAnswerError:
            return await self._gateway.ask(owner, request, shape)
