"""Reads and writes the note tables, inside a transaction the caller opens.

Every query is limited to one owner, except `version_id_is_used`.
"""

from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.schemas import Paragraph, VersionSummary
from sonder.notes.tables import ObjectRow, ObjectVersionRow, PassageRow


async def add_note_if_new(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> None:
    """If another transaction is adding the same note, wait for it first."""
    added = insert(ObjectRow).values(id=note_id, owner_id=owner)
    await session.execute(added.on_conflict_do_nothing())


async def lock_note(session: AsyncSession, owner: AccountId, note_id: UUID) -> bool:
    """Make other saves of this note wait until this transaction ends.

    False if the owner has no such note.
    """
    found = await session.scalar(
        select(ObjectRow.id)
        .where(ObjectRow.id == note_id, ObjectRow.owner_id == owner)
        .with_for_update()
    )
    return found is not None


def _versions_of(owner: AccountId) -> Select[ObjectVersionRow]:
    return (
        select(ObjectVersionRow)
        .join(ObjectRow, ObjectRow.id == ObjectVersionRow.object_id)
        .where(ObjectRow.owner_id == owner)
    )


async def version_by_id(
    session: AsyncSession, owner: AccountId, version_id: UUID
) -> ObjectVersionRow | None:
    return await session.scalar(
        _versions_of(owner).where(ObjectVersionRow.id == version_id)
    )


async def version_id_is_used(session: AsyncSession, version_id: UUID) -> bool:
    """Looks at every account, as IDs are unique across them. Gives no text."""
    found = await session.scalar(
        select(ObjectVersionRow.id).where(ObjectVersionRow.id == version_id)
    )
    return found is not None


async def version_by_number(
    session: AsyncSession, owner: AccountId, note_id: UUID, number: int
) -> ObjectVersionRow | None:
    return await session.scalar(
        _versions_of(owner).where(
            ObjectVersionRow.object_id == note_id,
            ObjectVersionRow.number == number,
        )
    )


async def latest_version(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> ObjectVersionRow | None:
    return await session.scalar(
        _versions_of(owner)
        .where(ObjectVersionRow.object_id == note_id)
        .order_by(ObjectVersionRow.number.desc())
        .limit(1)
    )


async def version_summaries(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> tuple[VersionSummary, ...]:
    """Newest first. The text is left out, as a note can have very many."""
    row = ObjectVersionRow
    found = await session.execute(
        select(row.id, row.number, row.based_on_id, row.created_at)
        .join(ObjectRow, ObjectRow.id == row.object_id)
        .where(row.object_id == note_id, ObjectRow.owner_id == owner)
        .order_by(row.number.desc())
    )
    return tuple(
        VersionSummary.model_validate(one, from_attributes=True) for one in found
    )


async def add_version(session: AsyncSession, row: ObjectVersionRow) -> None:
    session.add(row)
    # Paragraphs point at the version, so it has to be stored before them.
    await session.flush()
    # Read back the time the database gave it.
    await session.refresh(row)


async def update_passages(
    session: AsyncSession,
    owner: AccountId,
    version: ObjectVersionRow,
    paragraphs: tuple[Paragraph, ...],
) -> None:
    """Make the note's passages match the paragraphs of its newest version."""
    rows = await session.scalars(
        select(PassageRow)
        .join(ObjectRow, ObjectRow.id == PassageRow.object_id)
        .where(PassageRow.object_id == version.object_id, ObjectRow.owner_id == owner)
    )
    unused = {row.id: row for row in rows}
    for position, paragraph in enumerate(paragraphs):
        row = unused.pop(paragraph.id, None)
        if row is None:
            session.add(_new_passage(version, position, paragraph))
        else:
            _move_passage(row, version.id, position, paragraph.text)
    for removed in unused.values():
        removed.position = None


def _new_passage(
    version: ObjectVersionRow, position: int, paragraph: Paragraph
) -> PassageRow:
    return PassageRow(
        object_id=version.object_id,
        id=paragraph.id,
        position=position,
        text=paragraph.text,
        changed_in_id=version.id,
    )


def _move_passage(row: PassageRow, version_id: UUID, position: int, text: str) -> None:
    # A paragraph that comes back after being removed counts as changed.
    if row.text != text or row.position is None:
        row.changed_in_id = version_id
    row.text = text
    row.position = position
