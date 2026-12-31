"""The AI task that looks for contradictions between canon notes.

See contradictions.md.
"""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import (
    AccountModels,
    AiGateway,
    AiRequest,
    InvalidAnswerError,
    NoAiError,
    UnreadablePassageError,
)
from sonder.database.service import Database
from sonder.extraction.contradiction_answers import Clash
from sonder.extraction.contradiction_candidates import (
    CanonPairs,
    Pair,
    states_something,
)
from sonder.extraction.schemas import Store
from sonder.extraction.sendable import sendable
from sonder.graph.contradiction_service import (
    REASON_LENGTH,
    Contradictions,
    Line,
    NewContradiction,
    withdraw,
)
from sonder.notes.service import Note, NoteReferences, PrivacyLevel
from sonder.spaces.canon_service import CanonNotes

TASK = "find_contradictions"


class FindContradictions:
    """Only a canon note with another canon note beside it is sent anywhere."""

    def __init__(self, database: Database, models: AccountModels) -> None:
        self._database = database
        self._models = models
        self._references = NoteReferences(database)
        self._canon = CanonNotes(database)
        self._pairs = CanonPairs(database)
        self._contradictions = Contradictions(database)

    @property
    def name(self) -> str:
        return TASK

    async def read(self, owner: AccountId, note: Note) -> Store:
        """Raises a GatewayError."""
        note_id = note.version.note_id
        asked, found = await self._check(owner, note)

        async def store(session: AsyncSession) -> None:
            await self._contradictions.store_in(session, owner, note_id, asked, found)

        return store

    async def withdraw(
        self, session: AsyncSession, owner: AccountId, note_id: UUID
    ) -> None:
        await withdraw(session, owner, note_id)

    async def _check(
        self, owner: AccountId, note: Note
    ) -> tuple[list[frozenset[tuple[UUID, UUID]]], list[NewContradiction]]:
        """The pairs that were answered, and the contradictions among them."""
        asked: list[frozenset[tuple[UUID, UUID]]] = []
        found: list[NewContradiction] = []
        others = await self._canon.beside(owner, note.version.note_id)
        if not others:
            return asked, found
        gateway = await self._models.gateway(owner)
        pairs = await self._closest(gateway, owner, note, others)
        for pair in await self._private_first(owner, pairs):
            answer = await self._answer(gateway, owner, pair)
            if answer is None:
                continue
            asked.append(frozenset((pair.here, pair.there)))
            if answer.contradicts:
                found += await self._checked(owner, pair, answer)
        return asked, found

    async def _closest(
        self,
        gateway: AiGateway,
        owner: AccountId,
        note: Note,
        others: dict[UUID, tuple[UUID, ...]],
    ) -> tuple[Pair, ...]:
        note_id = note.version.note_id
        paragraphs = await sendable(self._references, owner, note_id, note.paragraphs)
        passages = tuple(
            (note_id, p.id) for p in paragraphs if states_something(p.text)
        )
        if not passages:
            return ()
        # Made on this computer, at no cost.
        made = await gateway.embed(owner, AiRequest(task=TASK, passages=passages))
        return await self._pairs.closest(owner, note_id, made, others)

    async def _private_first(
        self, owner: AccountId, pairs: Sequence[Pair]
    ) -> list[Pair]:
        """Those only the local model may read go first.

        If it is off, the job then waits before any cloud call is paid for.
        """
        levels = await self._references.paragraph_privacy(
            owner, {key for p in pairs for key in (p.here, p.there)}
        )

        def cloud_allowed(pair: Pair) -> bool:
            return all(
                levels.get(key) is PrivacyLevel.CLOUD_ALLOWED
                for key in (pair.here, pair.there)
            )

        return sorted(pairs, key=cloud_allowed)

    async def _answer(
        self, gateway: AiGateway, owner: AccountId, pair: Pair
    ) -> Clash | None:
        """One pair in each call, so one private note keeps only its pair local.

        One retry for a broken answer. None means the pair is left as it was.
        """
        request = AiRequest(task=TASK, passages=(pair.here, pair.there))
        try:
            try:
                return await gateway.ask(owner, request, Clash)
            except InvalidAnswerError:
                return await gateway.ask(owner, request, Clash)
        except (InvalidAnswerError, NoAiError, UnreadablePassageError):
            return None

    async def _checked(
        self, owner: AccountId, pair: Pair, answer: Clash
    ) -> list[NewContradiction]:
        """Nothing unless there is a reason and both quotes are really there."""
        keys = (pair.here, pair.there)
        texts = await self._references.paragraph_texts(owner, keys)
        quotes = (answer.first_quote.strip(), answer.second_quote.strip())
        reason = " ".join(answer.reason.split())[:REASON_LENGTH]
        real = all(
            quote and quote in texts.get(key, "")
            for key, quote in zip(keys, quotes, strict=True)
        )
        if not reason or not real:
            return []
        here, there = (
            Line(note_id=key[0], passage_id=key[1], quote=quote)
            for key, quote in zip(keys, quotes, strict=True)
        )
        return [NewContradiction(here=here, there=there, reason=reason)]
