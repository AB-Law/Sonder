"""A note's places in spaces, kept while it is in the bin."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.spaces import repository
from sonder.spaces.schemas import Frozen, NoteInAnotherWorldError, SharedNotesError
from sonder.spaces.separation import LinkedOutside, Worlds
from sonder.spaces.status_schemas import NoteStatus
from sonder.spaces.tables import SpaceMemberRow


class BinnedPlace(Frozen):
    space_id: UUID
    status: NoteStatus
    added_at: datetime


async def read_places_for_bin(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> tuple[BinnedPlace, ...]:
    rows = await session.scalars(
        select(SpaceMemberRow).where(
            SpaceMemberRow.owner_id == owner, SpaceMemberRow.object_id == note_id
        )
    )
    return tuple(
        BinnedPlace(
            space_id=row.space_id,
            status=NoteStatus(row.status),
            added_at=row.added_at,
        )
        for row in rows
    )


async def put_places_back(
    session: AsyncSession,
    owner: AccountId,
    note_id: UUID,
    places: tuple[BinnedPlace, ...],
    linked_outside: LinkedOutside,
) -> None:
    """Into each space that is still there and can still take it. A separate
    space moves the note into its world again.
    """
    worlds = Worlds(linked_outside)
    for place in places:
        space = await repository.space_by_id(session, owner, place.space_id)
        if space is None:
            continue
        try:
            await worlds.join(session, owner, space, note_id)
        except (NoteInAnotherWorldError, SharedNotesError):
            continue
        session.add(
            SpaceMemberRow(
                space_id=place.space_id,
                object_id=note_id,
                owner_id=owner,
                status=place.status.value,
                added_at=place.added_at,
            )
        )
        await session.flush()
