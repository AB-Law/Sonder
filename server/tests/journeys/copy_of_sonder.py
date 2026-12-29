"""One copy of Sonder as a journey uses it: real code and a real database."""

from dataclasses import dataclass, field
from datetime import date
from uuid import UUID, uuid4

from pydantic import SecretStr

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import (
    AiCall,
    AiGateway,
    CloudSettings,
    Company,
    KeyVault,
    LocalSettings,
    ModelChoice,
    Place,
    Provider,
)
from sonder.database.service import Database
from sonder.extraction.service import Matches, NameMatcher, NoteReader
from sonder.graph.service import Findings, FoundInNote, Links
from sonder.notes.service import (
    DailyPages,
    NewNote,
    NotePrivacy,
    Notes,
    PrivacySetting,
)
from sonder.settings import Settings
from tests.accounts_in_database import OWNER
from tests.journeys.pretend_models import KEYS, PretendCompanies, PretendOllama
from tests.notes.builders import change, new_note


@dataclass
class Sonder:
    settings: Settings
    database: Database
    ollama: PretendOllama = field(default_factory=PretendOllama)
    companies: PretendCompanies = field(default_factory=PretendCompanies)

    @property
    def cloud(self) -> CloudSettings:
        vault = KeyVault(self.settings.files_dir / "secret" / "ai-keys.key")
        return CloudSettings(self.database, vault, self.companies.transport())

    async def add_key(self, company: Company = Company.ANTHROPIC) -> None:
        await self.cloud.save_key(OWNER, company, SecretStr(KEYS[company]))
        await self.cloud.choose(OWNER, ModelChoice(company=company))

    async def gateway(self, owner: AccountId = OWNER) -> AiGateway:
        local = LocalSettings(self.database, self.settings, self.ollama.transport())
        providers: dict[Place, Provider] = {Place.LOCAL: await local.local_model(owner)}
        if cloud := await self.cloud.cloud_model(owner):
            providers[Place.CLOUD] = cloud
        return AiGateway(self.database, providers)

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

    async def read(self, note_id: UUID) -> Matches:
        """Read a note, match its names and store what was found.

        These are the three steps that issue 159 gives to the job queue. Once it
        is merged, journeys should run the worker here instead.
        """
        gateway = await self.gateway()
        found = await NoteReader(self.database, gateway).read(OWNER, note_id)
        matches = await NameMatcher(self.database, gateway).match(OWNER, found)
        await Findings(self.database).store(OWNER, matches.found)
        return matches

    async def found(self, note_id: UUID) -> FoundInNote:
        return await Findings(self.database).of_note(OWNER, note_id)

    async def items(self, note_id: UUID) -> list[str]:
        return sorted({m.name for m in (await self.found(note_id)).mentions})

    async def targets(self, note_id: UUID) -> list[UUID]:
        links = await Links(self.database).outgoing(OWNER, note_id)
        return [x.link.to_note_id for x in links]

    async def calls(self) -> tuple[AiCall, ...]:
        return await AiGateway(self.database, {}).calls(OWNER)
