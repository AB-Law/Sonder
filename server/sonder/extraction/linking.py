"""The AI task that reads a saved note, matches its names and keeps the result."""

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AccountModels
from sonder.database.service import Database
from sonder.extraction.matcher import NameMatcher
from sonder.extraction.reader import NoteReader
from sonder.extraction.schemas import Store
from sonder.graph.service import Findings
from sonder.notes.service import Note


class ReadAndLink:
    """Running it again replaces what the last run stored for the note."""

    def __init__(self, database: Database, models: AccountModels) -> None:
        self._database = database
        self._models = models
        self._findings = Findings(database)

    @property
    def name(self) -> str:
        return "read_and_link"

    async def read(self, owner: AccountId, note: Note) -> Store:
        gateway = await self._models.gateway(owner)
        reading = await NoteReader(self._database, gateway).read(
            owner, note.version.note_id
        )
        matches = await NameMatcher(self._database, gateway).match(owner, reading)

        async def store(session: AsyncSession) -> None:
            # The unsure matches are dropped until merging (issue 163) keeps them.
            await self._findings.store_in(session, owner, matches.found)

        return store
