"""Reads and writes the note tables, inside a transaction the caller opens."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.notes.schemas import Paragraph
from sonder.notes.tables import ObjectRow, ObjectVersionRow, PassageRow


async def add_note_if_new(session: AsyncSession, note_id: UUID) -> None:
    """If another transaction is adding the same note, wait for it first."""
    await session.execute(insert(ObjectRow).values(id=note_id).on_conflict_do_nothing())


async def lock_note(session: AsyncSession, note_id: UUID) -> bool:
    """Make other saves of this note wait until this transaction ends.

    False if there is no such note.
    """
    found = await session.scalar(
        select(ObjectRow.id).where(ObjectRow.id == note_id).with_for_update()
    )
    return found is not None


async def version_by_id(
    session: AsyncSession, version_id: UUID
) -> ObjectVersionRow | None:
    return await session.get(ObjectVersionRow, version_id)


async def version_by_number(
    session: AsyncSession, note_id: UUID, number: int
) -> ObjectVersionRow | None:
    return await session.scalar(
        select(ObjectVersionRow).where(
            ObjectVersionRow.object_id == note_id,
            ObjectVersionRow.number == number,
        )
    )


async def latest_version(
    session: AsyncSession, note_id: UUID
) -> ObjectVersionRow | None:
    return await session.scalar(
        select(ObjectVersionRow)
        .where(ObjectVersionRow.object_id == note_id)
        .order_by(ObjectVersionRow.number.desc())
        .limit(1)
    )


async def add_version(session: AsyncSession, row: ObjectVersionRow) -> None:
    session.add(row)
    # Paragraphs point at the version, so it has to be stored before them.
    await session.flush()
    # Read back the time the database gave it.
    await session.refresh(row)


async def update_passages(
    session: AsyncSession,
    version: ObjectVersionRow,
    paragraphs: tuple[Paragraph, ...],
) -> None:
    """Make the note's passages match the paragraphs of its newest version."""
    rows = await session.scalars(
        select(PassageRow).where(PassageRow.object_id == version.object_id)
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
