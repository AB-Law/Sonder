"""Reads and writes spaces, in the caller's transaction.

Every query is limited to one owner.
"""

from collections.abc import Collection
from uuid import UUID

from pydantic import JsonValue, TypeAdapter
from sqlalchemy import Select, delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.spaces.schemas import Block, Space, Switches, TemplateName
from sonder.spaces.tables import SpaceMemberRow, SpaceRow

_BLOCKS: TypeAdapter[tuple[Block, ...]] = TypeAdapter(tuple[Block, ...])


def _spaces(owner: AccountId) -> Select[SpaceRow]:
    return select(SpaceRow).where(SpaceRow.owner_id == owner)


def to_space(row: SpaceRow) -> Space:
    return Space(
        id=row.id,
        name=row.name,
        template=TemplateName(row.template),
        switches=Switches(status=row.has_status, timeline=row.has_timeline),
        blocks=_BLOCKS.validate_python(row.blocks),
        kept_separate=row.kept_separate,
        description=row.description,
    )


def _stored(blocks: tuple[Block, ...]) -> list[JsonValue]:
    return [block.model_dump(mode="json") for block in blocks]


def new_row(owner: AccountId, space: Space) -> SpaceRow:
    return SpaceRow(
        id=space.id,
        owner_id=owner,
        name=space.name,
        template=space.template.value,
        has_status=space.switches.status,
        has_timeline=space.switches.timeline,
        blocks=_stored(space.blocks),
        kept_separate=space.kept_separate,
        description=space.description,
    )


async def add_space_if_new(
    session: AsyncSession, owner: AccountId, space: Space
) -> bool:
    """False if the ID is taken."""
    row = new_row(owner, space)
    added = insert(SpaceRow).values(
        id=row.id,
        owner_id=owner,
        name=row.name,
        template=row.template,
        has_status=row.has_status,
        has_timeline=row.has_timeline,
        blocks=row.blocks,
        kept_separate=row.kept_separate,
        description=row.description,
    )
    statement = added.on_conflict_do_nothing().returning(SpaceRow.id)
    return await session.scalar(statement) is not None


async def space_by_id(
    session: AsyncSession, owner: AccountId, space_id: UUID
) -> Space | None:
    """Also makes the space wait to be deleted until this transaction ends."""
    row = await session.scalar(
        _spaces(owner).where(SpaceRow.id == space_id).with_for_update(read=True)
    )
    return None if row is None else to_space(row)


async def lock_space(
    session: AsyncSession, owner: AccountId, space_id: UUID
) -> Space | None:
    """Also makes every other use of the space wait until this transaction ends."""
    row = await session.scalar(
        _spaces(owner).where(SpaceRow.id == space_id).with_for_update()
    )
    return None if row is None else to_space(row)


async def set_kept_separate(
    session: AsyncSession, owner: AccountId, space_id: UUID
) -> None:
    await session.execute(
        update(SpaceRow)
        .where(SpaceRow.id == space_id, SpaceRow.owner_id == owner)
        .values(kept_separate=True)
    )


async def in_other_spaces(
    session: AsyncSession,
    owner: AccountId,
    space_id: UUID,
    note_ids: Collection[UUID],
) -> set[UUID]:
    """Which of these notes are also in a space other than this one."""
    rows = await session.scalars(
        select(SpaceMemberRow.object_id).where(
            SpaceMemberRow.owner_id == owner,
            SpaceMemberRow.space_id != space_id,
            SpaceMemberRow.object_id.in_(note_ids),
        )
    )
    return set(rows)


async def space_rows(session: AsyncSession, owner: AccountId) -> list[SpaceRow]:
    """Oldest first."""
    rows = await session.scalars(
        _spaces(owner).order_by(SpaceRow.created_at, SpaceRow.id)
    )
    return list(rows)


async def spaces_of_note(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> list[Space]:
    rows = await session.scalars(
        _spaces(owner)
        .join(SpaceMemberRow, SpaceMemberRow.space_id == SpaceRow.id)
        .where(SpaceMemberRow.object_id == note_id)
        .order_by(SpaceRow.created_at, SpaceRow.id)
    )
    return [to_space(row) for row in rows]


async def space_names(
    session: AsyncSession, owner: AccountId, note_ids: Collection[UUID]
) -> dict[UUID, tuple[str, ...]]:
    """The names of the spaces each of these notes is in, oldest space first."""
    rows = await session.execute(
        select(SpaceMemberRow.object_id, SpaceRow.name)
        .join(SpaceRow, SpaceRow.id == SpaceMemberRow.space_id)
        .where(SpaceRow.owner_id == owner, SpaceMemberRow.object_id.in_(note_ids))
        .order_by(SpaceRow.created_at, SpaceRow.id)
    )
    names: dict[UUID, tuple[str, ...]] = {}
    for note_id, name in rows:
        names[note_id] = (*names.get(note_id, ()), name)
    return names


async def set_name(
    session: AsyncSession, owner: AccountId, space_id: UUID, name: str
) -> None:
    await session.execute(
        update(SpaceRow)
        .where(SpaceRow.id == space_id, SpaceRow.owner_id == owner)
        .values(name=name)
    )


async def set_switches(
    session: AsyncSession, owner: AccountId, space_id: UUID, switches: Switches
) -> None:
    await session.execute(
        update(SpaceRow)
        .where(SpaceRow.id == space_id, SpaceRow.owner_id == owner)
        .values(has_status=switches.status, has_timeline=switches.timeline)
    )


async def set_blocks(
    session: AsyncSession,
    owner: AccountId,
    space_id: UUID,
    blocks: tuple[Block, ...],
) -> None:
    """The caller must know every type named is the owner's."""
    await session.execute(
        update(SpaceRow)
        .where(SpaceRow.id == space_id, SpaceRow.owner_id == owner)
        .values(blocks=_stored(blocks))
    )


async def remove_space(session: AsyncSession, owner: AccountId, space_id: UUID) -> bool:
    """Its memberships go with it. False if the owner has no such space."""
    removed = await session.scalar(
        delete(SpaceRow)
        .where(SpaceRow.id == space_id, SpaceRow.owner_id == owner)
        .returning(SpaceRow.id)
    )
    return removed is not None


async def add_member_if_new(
    session: AsyncSession, owner: AccountId, space_id: UUID, note_id: UUID
) -> None:
    """The caller must know the space and the note are the owner's."""
    added = insert(SpaceMemberRow).values(
        space_id=space_id, object_id=note_id, owner_id=owner
    )
    await session.execute(added.on_conflict_do_nothing())


async def remove_member(
    session: AsyncSession, owner: AccountId, space_id: UUID, note_id: UUID
) -> None:
    await session.execute(
        delete(SpaceMemberRow).where(
            SpaceMemberRow.owner_id == owner,
            SpaceMemberRow.space_id == space_id,
            SpaceMemberRow.object_id == note_id,
        )
    )


async def leave_other_spaces(
    session: AsyncSession, owner: AccountId, space_id: UUID, note_id: UUID
) -> None:
    await session.execute(
        delete(SpaceMemberRow).where(
            SpaceMemberRow.owner_id == owner,
            SpaceMemberRow.space_id != space_id,
            SpaceMemberRow.object_id == note_id,
        )
    )


async def remove_note_everywhere(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> None:
    await session.execute(
        delete(SpaceMemberRow).where(
            SpaceMemberRow.owner_id == owner, SpaceMemberRow.object_id == note_id
        )
    )


async def members(
    session: AsyncSession, owner: AccountId, space_id: UUID
) -> list[SpaceMemberRow]:
    """In the order the notes were added."""
    rows = await session.scalars(
        select(SpaceMemberRow)
        .where(SpaceMemberRow.owner_id == owner, SpaceMemberRow.space_id == space_id)
        .order_by(SpaceMemberRow.added_at, SpaceMemberRow.object_id)
    )
    return list(rows)


async def separate_names(session: AsyncSession, owner: AccountId) -> dict[UUID, str]:
    """The names of the spaces that are kept separate."""
    rows = await session.execute(
        select(SpaceRow.id, SpaceRow.name).where(
            SpaceRow.owner_id == owner, SpaceRow.kept_separate
        )
    )
    return dict(rows.tuples().all())
