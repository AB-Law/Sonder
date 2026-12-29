"""Connections in an export, and putting them back."""

from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph import connection_repository
from sonder.graph.connection_schemas import ArchivedConnection
from sonder.graph.connection_tables import ConnectionRow


async def read_connections(
    session: AsyncSession, owner: AccountId
) -> tuple[ArchivedConnection, ...]:
    """Every row, for an export."""
    rows = await connection_repository.all_of(session, owner)
    return tuple(
        ArchivedConnection.model_validate(row, from_attributes=True) for row in rows
    )


def restore_connections(
    session: AsyncSession, owner: AccountId, rows: Sequence[ArchivedConnection]
) -> None:
    session.add_all(
        ConnectionRow(**{**row.model_dump(), "state": row.state.value}, owner_id=owner)
        for row in rows
    )
