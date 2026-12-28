"""Spaces for export, import and note deletion, in the caller's transaction."""

from collections.abc import Collection, Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.spaces import repository
from sonder.spaces.schemas import (
    ArchivedSpace,
    ArchivedSpaceMember,
    UnknownBlockTypeError,
)
from sonder.spaces.tables import SpaceMemberRow, SpaceRow


async def read_spaces_archive(
    session: AsyncSession, owner: AccountId
) -> tuple[ArchivedSpace, ...]:
    """Give it a snapshot session, so the parts agree with each other."""
    archived: list[ArchivedSpace] = []
    for row in await repository.space_rows(session, owner):
        members = await repository.members(session, owner, row.id)
        archived.append(
            ArchivedSpace(
                **dict(repository.to_space(row)),
                created_at=row.created_at,
                members=tuple(
                    ArchivedSpaceMember(
                        note_id=member.object_id, added_at=member.added_at
                    )
                    for member in members
                ),
            )
        )
    return tuple(archived)


async def holds_spaces(session: AsyncSession, owner: AccountId) -> bool:
    found = await session.scalar(
        select(SpaceRow.id).where(SpaceRow.owner_id == owner).limit(1)
    )
    return found is not None


async def restore_spaces_archive(
    session: AsyncSession,
    owner: AccountId,
    spaces: Sequence[ArchivedSpace],
    own_types: Collection[UUID],
) -> None:
    """Call it after the notes and types are back. Every row gets this owner."""
    # The database does not stop a block from naming another account's type.
    used = {block.note_type_id for space in spaces for block in space.blocks}
    if not used <= set(own_types):
        raise UnknownBlockTypeError
    for space in spaces:
        row = repository.new_row(owner, space)
        row.created_at = space.created_at
        session.add(row)
    await session.flush()
    session.add_all(
        SpaceMemberRow(
            space_id=space.id,
            object_id=member.note_id,
            owner_id=owner,
            added_at=member.added_at,
        )
        for space in spaces
        for member in space.members
    )
    await session.flush()


async def forget_note(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """For deletion: take the note out of every space."""
    await repository.remove_note_everywhere(session, owner, note_id)
