"""The AI task that finds the views you state about topics. See views.md."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import (
    AccountModels,
    AiRequest,
    InvalidAnswerError,
    ModelUnavailableError,
)
from sonder.database.service import Database
from sonder.extraction import repository
from sonder.extraction.schemas import Status, Store
from sonder.extraction.sendable import sendable
from sonder.extraction.view_answers import ViewsRead
from sonder.extraction.view_quotes import kept_views
from sonder.extraction.view_switch_service import VIEWS_TASK, ViewSwitch
from sonder.graph.stated_view_service import NewView, StatedViews, withdraw
from sonder.notes.service import MAIN_WORLD_ID, Note, NoteReferences

# The task whose results this one goes by.
_READING = "read_and_link"


class FindViews:
    """Runs after a note is read. Only a note that mentions a topic is sent."""

    def __init__(self, database: Database, models: AccountModels) -> None:
        self._database = database
        self._models = models
        self._references = NoteReferences(database)
        self._views = StatedViews(database)
        self._switch = ViewSwitch(database)

    @property
    def name(self) -> str:
        return VIEWS_TASK

    async def read(self, owner: AccountId, note: Note) -> Store:
        """Raises a GatewayError."""
        note_id = note.version.note_id
        if not await self._switch.is_on(owner):
            return _leave_alone
        await self._wait_for_reading(owner, note_id)
        found = await self._find(owner, note)

        async def store(session: AsyncSession) -> None:
            await self._views.store_in(session, owner, note_id, found)

        return store

    async def withdraw(
        self, session: AsyncSession, owner: AccountId, note_id: UUID
    ) -> None:
        await withdraw(session, owner, note_id)

    async def _wait_for_reading(self, owner: AccountId, note_id: UUID) -> None:
        """Until the note is read there may be no topics yet, so try later."""
        async with self._database.transaction() as session:
            row = await repository.lock_job(session, owner, note_id, _READING)
            if row is not None and row.status == Status.WAITING.value:
                raise ModelUnavailableError

    async def _find(self, owner: AccountId, note: Note) -> Sequence[NewView]:
        note_id = note.version.note_id
        worlds = await self._references.worlds(owner, (note_id,))
        # In a story, what someone thinks is a character's view, not yours.
        if worlds.get(note_id) != MAIN_WORLD_ID:
            return ()
        topics = await self._views.topics_in(owner, note_id)
        if not topics:
            return ()
        paragraphs = await sendable(self._references, owner, note_id, note.paragraphs)
        if not paragraphs:
            return ()
        request = AiRequest(
            task=VIEWS_TASK, passages=tuple((note_id, p.id) for p in paragraphs)
        )
        return kept_views(await self._ask(owner, request), paragraphs, topics)

    async def _ask(self, owner: AccountId, request: AiRequest) -> ViewsRead:
        """One retry for a broken answer, as for reading a note."""
        gateway = await self._models.gateway(owner)
        try:
            return await gateway.ask(owner, request, ViewsRead)
        except InvalidAnswerError:
            return await gateway.ask(owner, request, ViewsRead)


async def _leave_alone(_session: AsyncSession) -> None:
    """With the switch off, the views already found stay."""
