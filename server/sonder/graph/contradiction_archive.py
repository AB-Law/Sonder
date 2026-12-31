"""Possible contradictions in an export, and putting them back."""

from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph import contradiction_repository
from sonder.graph.contradiction_schemas import ArchivedContradiction
from sonder.graph.contradiction_tables import ContradictionRow


async def read_contradictions(
    session: AsyncSession, owner: AccountId
) -> tuple[ArchivedContradiction, ...]:
    """Every row, dismissed ones too, for an export."""
    rows = await contradiction_repository.all_of(session, owner)
    return tuple(
        ArchivedContradiction.model_validate(row, from_attributes=True) for row in rows
    )


def restore_contradictions(
    session: AsyncSession, owner: AccountId, rows: Sequence[ArchivedContradiction]
) -> None:
    session.add_all(
        ContradictionRow(
            **{**row.model_dump(), "state": row.state.value}, owner_id=owner
        )
        for row in rows
    )
