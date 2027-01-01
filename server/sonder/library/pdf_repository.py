"""Reads and writes the attached_file table. Every query is limited to one owner."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.library.pdf_tables import AttachedFileRow


async def by_id(
    session: AsyncSession, owner: AccountId, file_id: UUID
) -> AttachedFileRow | None:
    row = AttachedFileRow
    return await session.scalar(
        select(row).where(row.id == file_id, row.owner_id == owner)
    )


async def by_words(
    session: AsyncSession, owner: AccountId, sha256: str
) -> AttachedFileRow | None:
    """The same file, if it is kept already."""
    row = AttachedFileRow
    return await session.scalar(
        select(row).where(row.owner_id == owner, row.sha256 == sha256).limit(1)
    )


async def of_note(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> Sequence[AttachedFileRow]:
    row = AttachedFileRow
    rows = await session.scalars(
        select(row)
        .where(row.owner_id == owner, row.note_id == note_id)
        .order_by(row.created_at, row.id)
    )
    return rows.all()


async def all_of(session: AsyncSession, owner: AccountId) -> Sequence[AttachedFileRow]:
    row = AttachedFileRow
    rows = await session.scalars(
        select(row).where(row.owner_id == owner).order_by(row.created_at, row.id)
    )
    return rows.all()
