"""What background work must know about a note before it keeps a result."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes import privacy_levels, repository
from sonder.notes.privacy_schemas import PrivacyLevel
from sonder.notes.schemas import Frozen
from sonder.notes.tables import ObjectRow, ObjectVersionRow


class CurrentNote(Frozen):
    """A note's newest version, and which models may read the note."""

    version_id: UUID
    level: PrivacyLevel


async def current_note(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> CurrentNote | None:
    """Locks the note until the transaction ends, so no save slips in between.

    None if the owner has no such note.
    """
    if not await repository.lock_note(session, owner, note_id):
        return None
    latest = await repository.latest_version(session, owner, note_id)
    states = await privacy_levels.states(session, owner, [note_id])
    if latest is None or note_id not in states:
        return None
    return CurrentNote(version_id=latest.id, level=states[note_id].level)


async def every_note_id(session: AsyncSession, owner: AccountId) -> tuple[UUID, ...]:
    """All of the owner's notes, oldest first."""
    found = await session.scalars(
        select(ObjectRow.id)
        .where(ObjectRow.owner_id == owner)
        .order_by(ObjectRow.created_at, ObjectRow.id)
    )
    return tuple(found)


async def current_versions(session: AsyncSession, owner: AccountId) -> dict[UUID, UUID]:
    """The newest version of each of the owner's notes, oldest note first."""
    newest = (
        select(ObjectVersionRow.id)
        .where(ObjectVersionRow.object_id == ObjectRow.id)
        .order_by(ObjectVersionRow.number.desc())
        .limit(1)
        .scalar_subquery()
    )
    rows = await session.execute(
        select(ObjectRow.id, newest)
        .where(ObjectRow.owner_id == owner)
        .order_by(ObjectRow.created_at, ObjectRow.id)
    )
    return {note_id: version_id for note_id, version_id in rows}
