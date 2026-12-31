"""Reads and writes `stated_view` rows, each for one owner."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.stated_view_schemas import ViewState
from sonder.graph.stated_view_tables import StatedViewRow


async def all_of(session: AsyncSession, owner: AccountId) -> Sequence[StatedViewRow]:
    rows = await session.scalars(
        select(StatedViewRow)
        .where(StatedViewRow.owner_id == owner)
        .order_by(StatedViewRow.created_at, StatedViewRow.id)
    )
    return rows.all()


async def of_note(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> Sequence[StatedViewRow]:
    rows = await session.scalars(
        select(StatedViewRow)
        .where(StatedViewRow.owner_id == owner, StatedViewRow.note_id == note_id)
        .order_by(StatedViewRow.created_at, StatedViewRow.id)
    )
    return rows.all()


async def drop_found(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """Your "not my view" stays."""
    await session.execute(
        delete(StatedViewRow).where(
            StatedViewRow.owner_id == owner,
            StatedViewRow.note_id == note_id,
            StatedViewRow.state == ViewState.FOUND.value,
        )
    )


async def withdraw(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """Remove the words kept from a note that is now "no AI"."""
    await drop_found(session, owner, note_id)
    await session.execute(
        update(StatedViewRow)
        .where(StatedViewRow.owner_id == owner, StatedViewRow.note_id == note_id)
        .values(quote=None)
    )


async def forget(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    await session.execute(
        delete(StatedViewRow).where(
            StatedViewRow.owner_id == owner, StatedViewRow.note_id == note_id
        )
    )
