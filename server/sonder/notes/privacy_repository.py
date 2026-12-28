"""Reads and writes `note_privacy`, and reads what privacy depends on.

Every query is limited to one owner.
"""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import distinct_on, insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.privacy_schemas import PrivacySetting
from sonder.notes.privacy_tables import NotePrivacyRow
from sonder.notes.schemas import Content
from sonder.notes.tables import ObjectRow, ObjectVersionRow


async def settings_of(
    session: AsyncSession, owner: AccountId, note_ids: Collection[UUID]
) -> dict[UUID, PrivacySetting]:
    """The setting of each of these notes that the owner has."""
    rows = await session.execute(
        select(ObjectRow.id, NotePrivacyRow.setting)
        .outerjoin(
            NotePrivacyRow,
            (NotePrivacyRow.owner_id == ObjectRow.owner_id)
            & (NotePrivacyRow.note_id == ObjectRow.id),
        )
        .where(ObjectRow.owner_id == owner, ObjectRow.id.in_(note_ids))
    )
    return {
        note_id: PrivacySetting(setting or PrivacySetting.DEFAULT)
        for note_id, setting in rows
    }


async def store(
    session: AsyncSession, owner: AccountId, note_id: UUID, setting: PrivacySetting
) -> None:
    if setting is PrivacySetting.DEFAULT:
        await session.execute(
            delete(NotePrivacyRow).where(
                NotePrivacyRow.owner_id == owner, NotePrivacyRow.note_id == note_id
            )
        )
        return
    added = insert(NotePrivacyRow).values(
        owner_id=owner, note_id=note_id, setting=setting.value
    )
    await session.execute(
        added.on_conflict_do_update(
            index_elements=[NotePrivacyRow.owner_id, NotePrivacyRow.note_id],
            set_={"setting": setting.value},
        )
    )


async def latest_contents(
    session: AsyncSession, owner: AccountId, note_ids: Collection[UUID]
) -> dict[UUID, Content]:
    """The newest document of each note."""
    rows = await session.execute(
        select(ObjectVersionRow.object_id, ObjectVersionRow.content)
        .join(ObjectRow, ObjectRow.id == ObjectVersionRow.object_id)
        .where(ObjectRow.owner_id == owner, ObjectVersionRow.object_id.in_(note_ids))
        .ext(distinct_on(ObjectVersionRow.object_id))
        .order_by(ObjectVersionRow.object_id, ObjectVersionRow.number.desc())
    )
    return {note_id: content for note_id, content in rows}
