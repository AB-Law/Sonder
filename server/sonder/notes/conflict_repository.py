"""The database queries for conflicts. Each is limited to one owner."""

from uuid import UUID

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from sonder.accounts.service import AccountId
from sonder.notes.conflict_tables import ConflictChoiceRow
from sonder.notes.tables import ObjectRow, ObjectVersionRow


async def side_version(
    session: AsyncSession, owner: AccountId, latest: ObjectVersionRow
) -> ObjectVersionRow | None:
    """The newest version that is still waiting for a choice.

    Such a version has no later one written from it, was not chosen about, and
    reads differently from the latest.
    """
    version = ObjectVersionRow
    later = aliased(ObjectVersionRow)
    written_from = exists().where(
        later.object_id == version.object_id, later.based_on_id == version.id
    )
    chosen = exists().where(
        ConflictChoiceRow.object_id == version.object_id,
        ConflictChoiceRow.version_id == version.id,
    )
    return await session.scalar(
        select(version)
        .join(ObjectRow, ObjectRow.id == version.object_id)
        .where(
            ObjectRow.owner_id == owner,
            version.object_id == latest.object_id,
            version.id != latest.id,
            version.content != latest.content,
            ~written_from,
            ~chosen,
        )
        .order_by(version.number.desc())
        .limit(1)
    )


async def is_chosen(
    session: AsyncSession, owner: AccountId, note_id: UUID, version_id: UUID
) -> bool:
    found = await session.scalar(
        select(ConflictChoiceRow.version_id)
        .join(ObjectRow, ObjectRow.id == ConflictChoiceRow.object_id)
        .where(
            ObjectRow.owner_id == owner,
            ConflictChoiceRow.object_id == note_id,
            ConflictChoiceRow.version_id == version_id,
        )
    )
    return found is not None


def record(session: AsyncSession, note_id: UUID, version_id: UUID) -> None:
    """The caller has locked the note, so it is known to be the owner's."""
    session.add(ConflictChoiceRow(object_id=note_id, version_id=version_id))
