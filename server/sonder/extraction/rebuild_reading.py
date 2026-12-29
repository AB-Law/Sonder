"""Reads one note into the new set: what it holds, then what it relates to."""

from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AccountModels, Place
from sonder.database.service import Database
from sonder.extraction import rebuild_progress
from sonder.extraction.findings import NoteChangedError
from sonder.extraction.linking import ReadAndLink
from sonder.extraction.rebuild_schemas import Choice, StepKey
from sonder.extraction.rebuild_tables import RebuildNoteRow
from sonder.extraction.relating import RelateNotes
from sonder.extraction.schemas import Store
from sonder.graph.result_set_service import working_in
from sonder.notes.service import Note, Notes, PrivacyLevel, current_note


class RebuildReader:
    """Reading a note again replaces what was read before, so a crash is safe."""

    def __init__(self, database: Database, models: AccountModels) -> None:
        self._database = database
        self._models = models
        self._notes = Notes(database)

    async def read(self, key: StepKey, choice: Choice, note_id: UUID) -> None:
        """Raises NoteNotFoundError, NoteChangedError or a GatewayError."""
        models = self._models.choosing(Place(choice.value))
        # A cloud choice without a key is refused before anything is read.
        await models.gateway(key.owner)
        with working_in(key.set_id):
            note = await self._notes.latest(key.owner, note_id)
            reading = ReadAndLink(self._database, models)
            await self._keep(key, note, await reading.read(key.owner, note))
            # After the first: it leaves alone what that one linked.
            relating = RelateNotes(self._database, models)
            store = await relating.read(key.owner, note)
            await self._keep(key, note, store, done=True)

    async def _keep(
        self, key: StepKey, note: Note, store: Store, *, done: bool = False
    ) -> None:
        note_id = note.version.note_id
        async with self._database.transaction() as session:
            row = await rebuild_progress.locked(session, key.owner)
            if row is None or row.ticket != key.ticket:
                return
            current = await current_note(session, key.owner, note_id)
            if current is None or current.version_id != note.version.id:
                raise NoteChangedError
            if current.level is not PrivacyLevel.NO_AI:
                await store(session)
            if done:
                await rebuild_progress.mark(session, _read(key, note, failed=False))

    async def give_up(self, key: StepKey, owner: AccountId, note_id: UUID) -> None:
        """Count it as read, so that the rest goes on."""
        note = await self._notes.latest(owner, note_id)
        async with self._database.transaction() as session:
            if await rebuild_progress.locked(session, owner):
                await rebuild_progress.mark(session, _read(key, note, failed=True))


def _read(key: StepKey, note: Note, *, failed: bool) -> RebuildNoteRow:
    return RebuildNoteRow(
        set_id=key.set_id,
        note_id=note.version.note_id,
        owner_id=key.owner,
        version_id=note.version.id,
        failed=failed,
    )
