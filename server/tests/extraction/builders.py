"""A pretend AI task on a real database, and ways to look at the queue."""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import date, timedelta
from uuid import UUID, uuid4

from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import (
    AiCall,
    AiGateway,
    AiRequest,
    Place,
    StandInProvider,
)
from sonder.database.service import Database
from sonder.extraction.service import AiQueue, JobKey, Store, Timing
from sonder.notes.service import (
    DailyPages,
    NewNote,
    Note,
    NotePrivacy,
    Notes,
    PrivacySetting,
)
from sonder.settings import Settings
from sonder.worker.app import run_worker
from tests.accounts_in_database import OWNER
from tests.notes.builders import change, new_note

NOW = timedelta()
# Every wait is nothing, so one run of the worker goes through them all.
AT_ONCE = Timing(pause=NOW, model_off=timedelta(hours=1), retries=(NOW, NOW))


class Names(BaseModel):
    names: list[str]


@dataclass
class FindPeople:
    """Asks a stand-in model through the real gateway. Remembers what it saved."""

    database: Database
    local: StandInProvider = field(
        default_factory=lambda: StandInProvider("local", '{"names": []}')
    )
    cloud: StandInProvider = field(
        default_factory=lambda: StandInProvider("cloud", '{"names": []}')
    )
    saved: dict[UUID, list[int]] = field(default_factory=dict[UUID, list[int]])
    # Run once, while the model is "working".
    meanwhile: Callable[[], Awaitable[None]] | None = None
    local_is_off: bool = False

    @property
    def name(self) -> str:
        return "find_people"

    async def read(self, owner: AccountId, note: Note) -> Store:
        providers = {Place.CLOUD: self.cloud}
        if not self.local_is_off:
            providers[Place.LOCAL] = self.local
        passages = tuple((note.version.note_id, p.id) for p in note.paragraphs)
        request = AiRequest(task=self.name, passages=passages)
        await AiGateway(self.database, providers).ask(owner, request, Names)
        if interruption := self.meanwhile:
            self.meanwhile = None
            await interruption()

        async def store(_session: AsyncSession) -> None:
            self.saved.setdefault(note.version.note_id, []).append(note.version.number)

        return store


@dataclass
class Setup:
    settings: Settings
    database: Database
    task: FindPeople

    def queue(self, timing: Timing = AT_ONCE) -> AiQueue:
        return AiQueue(self.database, [self.task], timing)

    async def work(self, timing: Timing = AT_ONCE) -> None:
        """Run the worker until no job is ready."""
        worker = run_worker(self.settings, wait=False, tasks=[self.task], timing=timing)
        await asyncio.wait_for(worker, 60)

    async def write(self, words: str = "Asha came round") -> NewNote:
        note = new_note((uuid4(), words))
        await Notes(self.database).create(OWNER, note)
        return note

    async def journal_page(self, words: str) -> UUID:
        page = await DailyPages(self.database).page(OWNER, date(2026, 1, 1))
        version = page.note.version
        await Notes(self.database).save(OWNER, change(version, (uuid4(), words)))
        return version.note_id

    async def choose(self, note_id: UUID, setting: str) -> None:
        privacy = NotePrivacy(self.database)
        await privacy.choose(OWNER, note_id, PrivacySetting(setting))

    async def queue_calls(self) -> tuple[AiCall, ...]:
        return await AiGateway(self.database, {}).calls(OWNER)

    async def forget_jobs(self, task_name: str) -> None:
        async with self.database.transaction() as session:
            await session.execute(
                text("DELETE FROM procrastinate_jobs WHERE task_name = :name"),
                {"name": task_name},
            )

    async def status(self, note_id: UUID) -> str | None:
        async with self.database.transaction() as session:
            return await session.scalar(
                text("SELECT status FROM ai_job WHERE note_id = :note"),
                {"note": note_id},
            )

    async def key(self, note_id: UUID) -> JobKey:
        """The job as it is queued now."""
        query = text(
            "SELECT owner_id AS owner, note_id, task, ticket FROM ai_job "
            "WHERE note_id = :note"
        )
        async with self.database.transaction() as session:
            row = (await session.execute(query, {"note": note_id})).one()
        return JobKey.model_validate(row, from_attributes=True)

    async def seconds_until_due(self) -> list[float]:
        """How far off each AI job not yet run is, oldest first."""
        query = text(
            "SELECT extract(epoch FROM scheduled_at - now())::float "
            "FROM procrastinate_jobs WHERE task_name = 'extraction.ai_job' "
            "AND status = 'todo' ORDER BY id"
        )
        async with self.database.transaction() as session:
            return [float(value) for value in await session.scalars(query)]
