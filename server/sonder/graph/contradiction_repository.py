"""Reads and writes `contradiction` rows, each for one owner."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import ColumnElement, delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.contradiction_schemas import ContradictionState
from sonder.graph.contradiction_tables import ContradictionRow


def _on_either_side(note_id: UUID) -> ColumnElement[bool]:
    return or_(
        ContradictionRow.note_id == note_id,
        ContradictionRow.other_note_id == note_id,
    )


async def all_of(session: AsyncSession, owner: AccountId) -> Sequence[ContradictionRow]:
    rows = await session.scalars(
        select(ContradictionRow)
        .where(ContradictionRow.owner_id == owner)
        .order_by(ContradictionRow.created_at, ContradictionRow.id)
    )
    return rows.all()


async def touching(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> Sequence[ContradictionRow]:
    """Oldest first."""
    rows = await session.scalars(
        select(ContradictionRow)
        .where(ContradictionRow.owner_id == owner, _on_either_side(note_id))
        .order_by(ContradictionRow.created_at, ContradictionRow.id)
    )
    return rows.all()


async def withdraw(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """Remove the words kept from a note that is now "no AI".

    Your dismissals stay, without the words.
    """
    await session.execute(
        delete(ContradictionRow).where(
            ContradictionRow.owner_id == owner,
            _on_either_side(note_id),
            ContradictionRow.state == ContradictionState.OPEN.value,
        )
    )
    await session.execute(
        update(ContradictionRow)
        .where(ContradictionRow.owner_id == owner, _on_either_side(note_id))
        .values(quote=None, other_quote=None, reason="")
    )


async def forget(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    await session.execute(
        delete(ContradictionRow).where(
            ContradictionRow.owner_id == owner, _on_either_side(note_id)
        )
    )
