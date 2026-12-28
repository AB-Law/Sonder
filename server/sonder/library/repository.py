"""Reads and writes the image table. Every query is limited to one owner."""

from collections.abc import Iterable, Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.library.tables import ImageRow


async def add_if_new(session: AsyncSession, row: ImageRow) -> None:
    """Does nothing if the ID is taken."""
    added = insert(ImageRow).values(
        id=row.id,
        owner_id=row.owner_id,
        note_id=row.note_id,
        content_type=row.content_type,
        sha256=row.sha256,
    )
    await session.execute(added.on_conflict_do_nothing())


async def add_all(session: AsyncSession, rows: Iterable[ImageRow]) -> None:
    """Raises at once if any of them does not fit."""
    session.add_all(rows)
    await session.flush()


async def by_id(
    session: AsyncSession, owner: AccountId, image_id: UUID
) -> ImageRow | None:
    return await session.scalar(
        select(ImageRow).where(ImageRow.id == image_id, ImageRow.owner_id == owner)
    )


async def all_of(session: AsyncSession, owner: AccountId) -> Sequence[ImageRow]:
    rows = await session.scalars(
        select(ImageRow)
        .where(ImageRow.owner_id == owner)
        .order_by(ImageRow.created_at, ImageRow.id)
    )
    return rows.all()


async def of_note(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> Sequence[ImageRow]:
    rows = await session.scalars(
        select(ImageRow).where(ImageRow.owner_id == owner, ImageRow.note_id == note_id)
    )
    return rows.all()
