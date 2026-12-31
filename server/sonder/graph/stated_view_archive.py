"""Views in an export, and putting them back."""

from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph import stated_view_repository
from sonder.graph.stated_view_schemas import ArchivedView
from sonder.graph.stated_view_tables import StatedViewRow


async def read_views(
    session: AsyncSession, owner: AccountId
) -> tuple[ArchivedView, ...]:
    """Every row, rejected ones too, for an export."""
    rows = await stated_view_repository.all_of(session, owner)
    return tuple(ArchivedView.model_validate(row, from_attributes=True) for row in rows)


def restore_views(
    session: AsyncSession, owner: AccountId, rows: Sequence[ArchivedView]
) -> None:
    session.add_all(
        StatedViewRow(**{**row.model_dump(), "state": row.state.value}, owner_id=owner)
        for row in rows
    )
