"""Reads and writes tags and collections, in the caller's transaction.

Every query is limited to one owner and one kind of group.
"""

from uuid import UUID

from sqlalchemy import Select, delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.group_schemas import Group, GroupKind
from sonder.notes.group_tables import GroupMemberRow, GroupRow


def _groups(owner: AccountId, kind: GroupKind) -> Select[GroupRow]:
    return select(GroupRow).where(
        GroupRow.owner_id == owner, GroupRow.kind == kind.value
    )


async def add_group_if_new(
    session: AsyncSession, owner: AccountId, kind: GroupKind, group: Group
) -> None:
    """Does nothing if the ID or the owner's name is taken."""
    added = insert(GroupRow).values(
        id=group.id, owner_id=owner, kind=kind.value, name=group.name
    )
    await session.execute(added.on_conflict_do_nothing())


async def group_by_id(
    session: AsyncSession, owner: AccountId, kind: GroupKind, group_id: UUID
) -> Group | None:
    """Also makes the group wait to be deleted until this transaction ends."""
    row = await session.scalar(
        _groups(owner, kind).where(GroupRow.id == group_id).with_for_update(read=True)
    )
    return None if row is None else Group(id=row.id, name=row.name)


async def all_groups(
    session: AsyncSession, owner: AccountId, kind: GroupKind
) -> list[Group]:
    rows = await session.scalars(_groups(owner, kind).order_by(GroupRow.name_key))
    return [Group(id=row.id, name=row.name) for row in rows]


async def groups_of_note(
    session: AsyncSession, owner: AccountId, kind: GroupKind, note_id: UUID
) -> list[Group]:
    rows = await session.scalars(
        _groups(owner, kind)
        .join(GroupMemberRow, GroupMemberRow.group_id == GroupRow.id)
        .where(GroupMemberRow.object_id == note_id)
        .order_by(GroupRow.name_key)
    )
    return [Group(id=row.id, name=row.name) for row in rows]


async def remove_group(
    session: AsyncSession, owner: AccountId, kind: GroupKind, group_id: UUID
) -> bool:
    """Its memberships go with it. False if the owner has no such group."""
    removed = await session.scalar(
        delete(GroupRow)
        .where(
            GroupRow.id == group_id,
            GroupRow.owner_id == owner,
            GroupRow.kind == kind.value,
        )
        .returning(GroupRow.id)
    )
    return removed is not None


async def add_member_if_new(
    session: AsyncSession, owner: AccountId, group_id: UUID, note_id: UUID
) -> None:
    """The caller must know the group and the note are the owner's."""
    added = insert(GroupMemberRow).values(
        group_id=group_id, object_id=note_id, owner_id=owner
    )
    await session.execute(added.on_conflict_do_nothing())


async def remove_member(
    session: AsyncSession, owner: AccountId, group_id: UUID, note_id: UUID
) -> None:
    await session.execute(
        delete(GroupMemberRow).where(
            GroupMemberRow.owner_id == owner,
            GroupMemberRow.group_id == group_id,
            GroupMemberRow.object_id == note_id,
        )
    )


async def member_ids(
    session: AsyncSession, owner: AccountId, group_id: UUID
) -> list[UUID]:
    """In the order the notes were added."""
    rows = await session.scalars(
        select(GroupMemberRow.object_id)
        .where(GroupMemberRow.owner_id == owner, GroupMemberRow.group_id == group_id)
        .order_by(GroupMemberRow.added_at, GroupMemberRow.object_id)
    )
    return list(rows)
