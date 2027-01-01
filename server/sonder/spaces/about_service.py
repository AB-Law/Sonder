"""What the writer says a space is about: changing it, and reading it for AI."""

from collections.abc import Collection
from uuid import UUID

import httpx2
from sqlalchemy import select, update

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AccountModels
from sonder.database.service import Database
from sonder.settings import Settings
from sonder.spaces import repository
from sonder.spaces.schemas import Space, SpaceNotFoundError
from sonder.spaces.tables import SpaceMemberRow, SpaceRow


def models_knowing_spaces(
    database: Database,
    settings: Settings,
    transport: httpx2.AsyncBaseTransport | None = None,
) -> AccountModels:
    """The models, told what the spaces of the notes they read are about."""
    about = SpaceAbout(database)
    return AccountModels(database, settings, transport, about.of_notes)


class SpaceAbout:
    def __init__(self, database: Database) -> None:
        self._database = database

    async def describe(
        self, owner: AccountId, space_id: UUID, description: str
    ) -> Space:
        async with self._database.transaction() as session:
            await session.execute(
                update(SpaceRow)
                .where(SpaceRow.id == space_id, SpaceRow.owner_id == owner)
                .values(description=description)
            )
            space = await repository.space_by_id(session, owner, space_id)
        if space is None:
            raise SpaceNotFoundError(space_id)
        return space

    async def of_notes(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> tuple[str, ...]:
        """One line for each described space that holds any of these notes."""
        async with self._database.transaction() as session:
            rows = await session.execute(
                select(SpaceRow.name, SpaceRow.description)
                .where(
                    SpaceRow.owner_id == owner,
                    SpaceRow.description != "",
                    SpaceRow.id.in_(
                        select(SpaceMemberRow.space_id).where(
                            SpaceMemberRow.owner_id == owner,
                            SpaceMemberRow.object_id.in_(note_ids),
                        )
                    ),
                )
                .order_by(SpaceRow.created_at, SpaceRow.id)
            )
        return tuple(f"{name}: {description}" for name, description in rows)
