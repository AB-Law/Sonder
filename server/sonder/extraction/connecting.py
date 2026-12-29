"""The AI task that finds connections for the "Me" page. See connecting.md."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import (
    AccountModels,
    AiGateway,
    AiRequest,
    InvalidAnswerError,
    ModelUnavailableError,
    NoAiError,
    UnreadablePassageError,
)
from sonder.database.service import Database
from sonder.extraction.connection_answers import Noticed
from sonder.extraction.connection_candidates import ConnectionCandidates
from sonder.extraction.schemas import Store
from sonder.graph.connection_service import (
    REASON_LENGTH,
    Connections,
    Lead,
    NewConnection,
    Side,
    withdraw,
)
from sonder.notes.service import Note, NoteReferences, ParagraphKey

TASK = "find_connections"


class ConnectionFinder:
    """Asks about a few pairs that include one note, and stores nothing."""

    def __init__(self, database: Database, gateway: AiGateway) -> None:
        self._references = NoteReferences(database)
        self._connections = Connections(database)
        self._candidates = ConnectionCandidates(database)
        self._gateway = gateway

    async def find(self, owner: AccountId, note_id: UUID) -> tuple[NewConnection, ...]:
        """Every answer, "no" too. Raises a GatewayError.

        With the model on your computer off, the pairs that need it are passed
        over. If that leaves nothing, the job waits for it.
        """
        leads = await self._connections.leads(owner, note_id)
        found: list[NewConnection] = []
        off: ModelUnavailableError | None = None
        for lead in await self._candidates.of_note(owner, note_id, leads):
            try:
                if answer := await self.compare(owner, lead):
                    found.append(answer)
            except ModelUnavailableError as error:
                off = error
        if off is not None and not found:
            raise off
        return tuple(found)

    async def compare(self, owner: AccountId, lead: Lead) -> NewConnection | None:
        """One pair in each call, so one private note keeps only its pair local.

        None if the pair cannot be asked about.
        """
        keys: tuple[ParagraphKey, ParagraphKey] = (
            (lead.here.note_id, lead.here.passage_id),
            (lead.there.note_id, lead.there.passage_id),
        )
        request = AiRequest(task=TASK, passages=keys)
        try:
            answer = await self._ask(owner, request)
        except (InvalidAnswerError, NoAiError, UnreadablePassageError):
            # Broken twice, or one side may no longer be read: leave this pair.
            return None
        return await self._checked(owner, keys, answer)

    async def _ask(self, owner: AccountId, request: AiRequest) -> Noticed:
        """One retry for a broken answer, as for reading a note."""
        try:
            return await self._gateway.ask(owner, request, Noticed)
        except InvalidAnswerError:
            return await self._gateway.ask(owner, request, Noticed)

    async def _checked(
        self,
        owner: AccountId,
        keys: tuple[ParagraphKey, ParagraphKey],
        answer: Noticed,
    ) -> NewConnection:
        """A "no" unless there is a reason and both quotes are really there."""
        reason = " ".join(answer.reason.split())[:REASON_LENGTH]
        texts = await self._references.paragraph_texts(owner, keys)
        quotes = (answer.first_quote.strip(), answer.second_quote.strip())
        yes = bool(answer.connected and reason) and all(
            quote and quote in texts.get(key, "")
            for key, quote in zip(keys, quotes, strict=True)
        )
        one, other = (
            Side(note_id=note, passage_id=passage, quote=quote if yes else "")
            for (note, passage), quote in zip(keys, quotes, strict=True)
        )
        return NewConnection(one=one, other=other, reason=reason if yes else "")


class FindConnections:
    """Runs after a note is read. What you kept or rejected is never touched."""

    def __init__(self, database: Database, models: AccountModels) -> None:
        self._database = database
        self._models = models
        self._connections = Connections(database)

    @property
    def name(self) -> str:
        return TASK

    async def read(self, owner: AccountId, note: Note) -> Store:
        note_id = note.version.note_id
        gateway = await self._models.gateway(owner)
        found = await ConnectionFinder(self._database, gateway).find(owner, note_id)

        async def store(session: AsyncSession) -> None:
            await self._connections.store_in(session, owner, note_id, found)

        return store

    async def withdraw(
        self, session: AsyncSession, owner: AccountId, note_id: UUID
    ) -> None:
        await withdraw(session, owner, note_id)
