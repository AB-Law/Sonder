"""Reads and changes the privacy setting of a note."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database, Job, queue_job
from sonder.notes import privacy_levels, privacy_repository, repository
from sonder.notes.privacy_schemas import (
    PRIVACY_CHANGED_JOB,
    PrivacyChanged,
    PrivacyDetail,
    PrivacySetting,
    PrivacyState,
)
from sonder.notes.schemas import NoteNotFoundError


class NotePrivacy:
    """Every method takes the owner, and sees only that account's notes."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def get(self, owner: AccountId, note_id: UUID) -> PrivacyDetail:
        async with self._database.transaction() as session:
            return await _detail(session, owner, note_id)

    async def choose(
        self, owner: AccountId, note_id: UUID, setting: PrivacySetting
    ) -> PrivacyDetail:
        """Choosing what is already chosen changes nothing."""
        async with self._database.transaction() as session:
            if not await repository.lock_note(session, owner, note_id):
                raise NoteNotFoundError(note_id)
            if (await _state(session, owner, note_id)).setting is not setting:
                await privacy_repository.store(session, owner, note_id, setting)
                await announce_privacy(session, owner, note_id)
            return await _detail(session, owner, note_id)


async def announce_privacy(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> None:
    """Queue PrivacyChanged. It is committed with the change, or not at all."""
    changed = PrivacyChanged(owner_id=owner, note_id=note_id)
    arguments = {
        "owner_id": str(changed.owner_id),
        "note_id": str(changed.note_id),
    }
    job = Job(PRIVACY_CHANGED_JOB, arguments, lock=f"notes:{owner}")
    await queue_job(session, job)


async def _state(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> PrivacyState:
    found = await privacy_levels.states(session, owner, [note_id])
    if note_id not in found:
        raise NoteNotFoundError(note_id)
    return found[note_id]


async def _detail(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> PrivacyDetail:
    state = await _state(session, owner, note_id)
    return PrivacyDetail(
        setting=state.setting,
        level=state.level,
        place=await privacy_levels.place(session, owner, note_id),
        held_back=await privacy_levels.held_back(session, owner, note_id, state.level),
    )
