"""One copy of Sonder as a journey uses it: real code and a real database."""

import asyncio
from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4

import httpx2
from pydantic import SecretStr
from sqlalchemy import text

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import (
    AccountModels,
    AiCall,
    AiGateway,
    CloudSettings,
    Company,
    KeyVault,
    ModelChoice,
)
from sonder.database.service import Database
from sonder.extraction.service import (
    NameMatcher,
    NoteReader,
    Suggestion,
    note_tasks,
)
from sonder.graph.service import Findings, FoundInNote, Links
from sonder.notes.service import (
    DailyPages,
    NewNote,
    NotePrivacy,
    Notes,
    PrivacySetting,
)
from sonder.settings import Settings
from sonder.worker.app import run_worker
from tests.accounts_in_database import OWNER
from tests.extraction.builders import AT_ONCE
from tests.journeys.pretend_models import (
    KEYS,
    PretendCompanies,
    PretendOllama,
    one_connection,
)
from tests.notes.builders import change, new_note


@dataclass
class Sonder:
    settings: Settings
    database: Database
    ollama: PretendOllama = field(default_factory=PretendOllama)
    companies: PretendCompanies = field(default_factory=PretendCompanies)

    @property
    def transport(self) -> httpx2.MockTransport:
        return one_connection(self.ollama, self.companies)

    @property
    def cloud(self) -> CloudSettings:
        vault = KeyVault(self.settings.secret_file)
        return CloudSettings(self.database, vault, self.transport)

    async def add_key(self, company: Company = Company.ANTHROPIC) -> None:
        await self.cloud.save_key(OWNER, company, SecretStr(KEYS[company]))
        await self.cloud.choose(OWNER, ModelChoice(company=company))

    async def work(self) -> None:
        """Run the real worker until no job is ready, with no wait after a save."""
        tasks = note_tasks(self.database, self.settings, self.transport)
        worker = run_worker(self.settings, wait=False, tasks=tasks, timing=AT_ONCE)
        await asyncio.wait_for(worker, 60)

    async def write(self, *lines: str, owner: AccountId = OWNER) -> NewNote:
        note = new_note(*((uuid4(), line) for line in lines))
        await Notes(self.database).create(owner, note)
        return note

    async def journal(self, *lines: str, day: date = date(2026, 1, 1)) -> UUID:
        page = await DailyPages(self.database).page(OWNER, day)
        await self.rewrite(page.note.version.note_id, *lines)
        return page.note.version.note_id

    async def rewrite(self, note_id: UUID, *lines: str) -> None:
        """Change the words. A paragraph keeps its ID by its place."""
        notes = Notes(self.database)
        latest = await notes.latest(OWNER, note_id)
        ids = [p.id for p in latest.paragraphs]
        ids += [uuid4() for _ in lines[len(ids) :]]
        await notes.save(OWNER, change(latest.version, *zip(ids, lines, strict=False)))

    async def who_may_read(self, note_id: UUID, setting: PrivacySetting) -> None:
        await NotePrivacy(self.database).choose(OWNER, note_id, setting)

    async def suggestions(self, note_id: UUID) -> tuple[Suggestion, ...]:
        """The doubtful matches. They are not stored yet (issue 163), so ask again."""
        models = AccountModels(self.database, self.settings, self.transport)
        gateway = await models.gateway(OWNER)
        found = await NoteReader(self.database, gateway).read(OWNER, note_id)
        matches = await NameMatcher(self.database, gateway).match(OWNER, found)
        return matches.suggestions

    async def job(self, note_id: UUID) -> str:
        """Where the note's reading job has got to."""
        query = text(
            "SELECT status FROM ai_job WHERE note_id = :note AND task = 'read_and_link'"
        )
        async with self.database.transaction() as session:
            return str(await session.scalar(query, {"note": note_id}))

    async def found(self, note_id: UUID) -> FoundInNote:
        return await Findings(self.database).of_note(OWNER, note_id)

    async def items(self, note_id: UUID) -> list[str]:
        return sorted({m.name for m in (await self.found(note_id)).mentions})

    async def targets(self, note_id: UUID) -> list[UUID]:
        links = await Links(self.database).outgoing(OWNER, note_id)
        return [x.link.to_note_id for x in links]

    async def calls(self) -> tuple[AiCall, ...]:
        return await AiGateway(self.database, {}).calls(OWNER)
