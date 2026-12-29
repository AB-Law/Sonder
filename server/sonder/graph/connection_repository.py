"""Reads and writes `connection` rows, each for one owner."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import ColumnElement, delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.connection_schemas import ConnectionState
from sonder.graph.connection_tables import ConnectionRow

_UNDECIDED = (ConnectionState.SUGGESTED.value, ConnectionState.NONE.value)


async def all_of(session: AsyncSession, owner: AccountId) -> Sequence[ConnectionRow]:
    """Newest first."""
    rows = await session.scalars(
        select(ConnectionRow)
        .where(ConnectionRow.owner_id == owner)
        .order_by(ConnectionRow.created_at.desc(), ConnectionRow.id)
    )
    return rows.all()


async def touching(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> Sequence[ConnectionRow]:
    rows = await session.scalars(
        select(ConnectionRow).where(
            ConnectionRow.owner_id == owner, _either_end(note_id)
        )
    )
    return rows.all()


async def forget(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    await session.execute(
        delete(ConnectionRow).where(
            ConnectionRow.owner_id == owner, _either_end(note_id)
        )
    )


async def withdraw(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """Remove what was made from the note's words. A "no" of yours stays."""
    await session.execute(
        delete(ConnectionRow).where(
            ConnectionRow.owner_id == owner,
            _either_end(note_id),
            ConnectionRow.state != ConnectionState.REJECTED.value,
        )
    )
    for row in await touching(session, owner, note_id):
        row.reason = row.first_quote = row.second_quote = None


async def drop(session: AsyncSession, owner: AccountId, ids: frozenset[UUID]) -> None:
    """Only those you have not answered."""
    await session.execute(
        delete(ConnectionRow).where(
            ConnectionRow.owner_id == owner,
            ConnectionRow.id.in_(ids),
            ConnectionRow.state.in_(_UNDECIDED),
        )
    )


def _either_end(note_id: UUID) -> ColumnElement[bool]:
    return or_(
        ConnectionRow.first_note_id == note_id,
        ConnectionRow.second_note_id == note_id,
    )
