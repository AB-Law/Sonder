"""The AI task that finds notes related to one that was saved. See relating.md."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import (
    AccountModels,
    AiGateway,
    AiRequest,
    Embeddings,
    InvalidAnswerError,
    NoAiError,
    UnreadablePassageError,
)
from sonder.database.service import Database
from sonder.extraction.related_answers import Connection
from sonder.extraction.related_candidates import Candidate, Candidates, long_enough
from sonder.extraction.schemas import Store
from sonder.extraction.sendable import sendable
from sonder.graph.related_service import (
    REASON_LENGTH,
    NewRelated,
    Quoted,
    RelatedNotes,
)
from sonder.notes.service import (
    Note,
    NoteReferences,
    ParagraphKey,
    PrivacyLevel,
)

TASK = "relate_notes"


class NoteRelater:
    """Asks which other notes connect with one note, and stores nothing."""

    def __init__(self, database: Database, gateway: AiGateway) -> None:
        self._references = NoteReferences(database)
        self._candidates = Candidates(database)
        self._gateway = gateway

    async def find(
        self, owner: AccountId, note: Note, known: frozenset[UUID]
    ) -> tuple[NewRelated, ...]:
        """Raises a GatewayError. `known` notes are not looked at."""
        made = await self._embed(owner, note)
        if made is None:
            return ()
        note_id = note.version.note_id
        near = await self._candidates.of_note(owner, note_id, made, known)
        found: list[NewRelated] = []
        for candidate in await self._private_first(owner, near):
            if related := await self._compare(owner, candidate):
                found.append(related)
        return tuple(found)

    async def _embed(self, owner: AccountId, note: Note) -> Embeddings | None:
        note_id = note.version.note_id
        paragraphs = await sendable(self._references, owner, note_id, note.paragraphs)
        passages = tuple((note_id, p.id) for p in paragraphs if long_enough(p.text))
        if not passages:
            return None
        return await self._gateway.embed(owner, AiRequest(task=TASK, passages=passages))

    async def _private_first(
        self, owner: AccountId, near: Sequence[Candidate]
    ) -> list[Candidate]:
        """Those only the local model may read go first.

        If it is off, the job then waits before any cloud call is paid for.
        """
        levels = await self._references.paragraph_privacy(
            owner, {key for c in near for key in (c.here, c.there)}
        )

        def cloud_allowed(candidate: Candidate) -> bool:
            return all(
                levels.get(key) is PrivacyLevel.CLOUD_ALLOWED
                for key in (candidate.here, candidate.there)
            )

        return sorted(near, key=cloud_allowed)

    async def _compare(
        self, owner: AccountId, candidate: Candidate
    ) -> NewRelated | None:
        """One pair in each call, so one private note keeps only its pair local."""
        request = AiRequest(task=TASK, passages=(candidate.here, candidate.there))
        try:
            answer = await self._ask(owner, request)
        except (InvalidAnswerError, NoAiError, UnreadablePassageError):
            # Broken twice, or one side may no longer be read: leave this pair.
            return None
        if not answer.connected:
            return None
        return await self._checked(owner, candidate, answer)

    async def _ask(self, owner: AccountId, request: AiRequest) -> Connection:
        """One retry for a broken answer, as for reading a note."""
        try:
            return await self._gateway.ask(owner, request, Connection)
        except InvalidAnswerError:
            return await self._gateway.ask(owner, request, Connection)

    async def _checked(
        self, owner: AccountId, candidate: Candidate, answer: Connection
    ) -> NewRelated | None:
        """None unless there is a reason and both quotes are really there."""
        reason = " ".join(answer.reason.split())[:REASON_LENGTH]
        keys: tuple[ParagraphKey, ParagraphKey] = (candidate.here, candidate.there)
        texts = await self._references.paragraph_texts(owner, keys)
        quotes = (answer.first_quote.strip(), answer.second_quote.strip())
        real = all(
            quote and quote in texts.get(key, "")
            for key, quote in zip(keys, quotes, strict=True)
        )
        if not reason or not real:
            return None
        return NewRelated(
            to_note_id=candidate.there[0],
            reason=reason,
            here=Quoted(passage_id=candidate.here[1], quote=quotes[0]),
            there=Quoted(passage_id=candidate.there[1], quote=quotes[1]),
        )


class RelateNotes:
    """A link already there is kept while its words are, and is not asked again."""

    def __init__(self, database: Database, models: AccountModels) -> None:
        self._database = database
        self._models = models
        self._related = RelatedNotes(database)

    @property
    def name(self) -> str:
        return TASK

    async def read(self, owner: AccountId, note: Note) -> Store:
        note_id = note.version.note_id
        before = await self._related.compared(owner, note_id)
        relater = NoteRelater(self._database, await self._models.gateway(owner))
        found = await relater.find(owner, note, before.known)

        async def store(session: AsyncSession) -> None:
            await self._related.store_in(session, owner, note_id, found, before.stale)

        return store
