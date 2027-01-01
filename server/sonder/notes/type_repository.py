"""Reads and writes note types and field values, in the caller's transaction.

Every query is limited to one owner.
"""

from collections import defaultdict
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.tables import ObjectRow
from sonder.notes.type_schemas import (
    FieldDefinition,
    FieldKind,
    FieldValue,
    NoteType,
)
from sonder.notes.type_tables import FieldRow, FieldValueRow, NoteTypeRow

_VALUE: TypeAdapter[FieldValue] = TypeAdapter(FieldValue)


async def add_type_if_new(
    session: AsyncSession, owner: AccountId, type_id: UUID, name: str
) -> bool:
    """False if the ID or the owner's name is taken."""
    added = insert(NoteTypeRow).values(id=type_id, owner_id=owner, name=name)
    statement = added.on_conflict_do_nothing().returning(NoteTypeRow.id)
    return await session.scalar(statement) is not None


async def add_field_if_new(
    session: AsyncSession, type_id: UUID, position: int, field: FieldDefinition
) -> bool:
    """The caller must know the type is the owner's. False if ID or name is taken."""
    added = insert(FieldRow).values(
        id=field.id,
        type_id=type_id,
        position=position,
        name=field.name,
        kind=field.kind.value,
        choices=list(field.choices),
    )
    statement = added.on_conflict_do_nothing().returning(FieldRow.id)
    return await session.scalar(statement) is not None


async def lock_type(session: AsyncSession, owner: AccountId, type_id: UUID) -> bool:
    """Make other changes to this type wait. False if the owner has no such type."""
    found = await session.scalar(
        select(NoteTypeRow.id)
        .where(NoteTypeRow.id == type_id, NoteTypeRow.owner_id == owner)
        .with_for_update()
    )
    return found is not None


async def lock_types(session: AsyncSession, owner: AccountId) -> set[UUID]:
    """The owner's types. None of them can be deleted until the caller is done."""
    rows = await session.scalars(
        select(NoteTypeRow.id)
        .where(NoteTypeRow.owner_id == owner)
        .with_for_update(read=True)
    )
    return set(rows)


async def rename_type(
    session: AsyncSession, owner: AccountId, type_id: UUID, name: str
) -> None:
    """The caller must have locked the type and know the name is free."""
    await session.execute(
        update(NoteTypeRow)
        .where(NoteTypeRow.id == type_id, NoteTypeRow.owner_id == owner)
        .values(name=name)
    )


async def remove_type(session: AsyncSession, owner: AccountId, type_id: UUID) -> None:
    """The type, its fields and what notes held in them. The notes stay.

    The caller must have locked the type.
    """
    await session.execute(
        update(ObjectRow)
        .where(ObjectRow.owner_id == owner, ObjectRow.type_id == type_id)
        .values(type_id=None)
    )
    fields = select(FieldRow.id).where(FieldRow.type_id == type_id)
    await session.execute(
        delete(FieldValueRow).where(FieldValueRow.field_id.in_(fields))
    )
    await session.execute(delete(FieldRow).where(FieldRow.type_id == type_id))
    await session.execute(
        delete(NoteTypeRow).where(
            NoteTypeRow.id == type_id, NoteTypeRow.owner_id == owner
        )
    )


async def all_types(session: AsyncSession, owner: AccountId) -> list[NoteType]:
    rows = await session.scalars(
        select(NoteTypeRow)
        .where(NoteTypeRow.owner_id == owner)
        .order_by(NoteTypeRow.name)
    )
    fields = await _fields_by_type(session, owner)
    return [
        NoteType(id=row.id, name=row.name, fields=tuple(fields[row.id])) for row in rows
    ]


async def type_by_id(
    session: AsyncSession, owner: AccountId, type_id: UUID
) -> NoteType | None:
    types = await all_types(session, owner)
    return next((found for found in types if found.id == type_id), None)


async def _fields_by_type(
    session: AsyncSession, owner: AccountId
) -> defaultdict[UUID, list[FieldDefinition]]:
    rows = await session.scalars(
        select(FieldRow)
        .join(NoteTypeRow, NoteTypeRow.id == FieldRow.type_id)
        .where(NoteTypeRow.owner_id == owner)
        .order_by(FieldRow.position)
    )
    fields: defaultdict[UUID, list[FieldDefinition]] = defaultdict(list)
    for row in rows:
        fields[row.type_id].append(
            FieldDefinition(
                id=row.id,
                name=row.name,
                kind=FieldKind(row.kind),
                choices=tuple(row.choices),
            )
        )
    return fields


async def type_of_note(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> UUID | None:
    """The caller must know the note is the owner's."""
    return await session.scalar(
        select(ObjectRow.type_id).where(
            ObjectRow.id == note_id, ObjectRow.owner_id == owner
        )
    )


async def set_type_of_note(
    session: AsyncSession, owner: AccountId, note_id: UUID, type_id: UUID | None
) -> None:
    await session.execute(
        update(ObjectRow)
        .where(ObjectRow.id == note_id, ObjectRow.owner_id == owner)
        .values(type_id=type_id)
    )


async def values_of_note(
    session: AsyncSession, owner: AccountId, note_id: UUID, type_id: UUID | None
) -> dict[UUID, FieldValue]:
    """Only the values of that type's fields. Others stay stored."""
    rows = await session.scalars(
        select(FieldValueRow)
        .join(ObjectRow, ObjectRow.id == FieldValueRow.object_id)
        .join(FieldRow, FieldRow.id == FieldValueRow.field_id)
        .where(
            ObjectRow.id == note_id,
            ObjectRow.owner_id == owner,
            FieldRow.type_id == type_id,
        )
    )
    return {row.field_id: _VALUE.validate_python(row.value) for row in rows}


async def set_value(
    session: AsyncSession, note_id: UUID, field_id: UUID, value: FieldValue
) -> None:
    """The caller must know the note and the field are the owner's."""
    added = insert(FieldValueRow).values(
        object_id=note_id, field_id=field_id, value=value
    )
    await session.execute(
        added.on_conflict_do_update(
            index_elements=[FieldValueRow.object_id, FieldValueRow.field_id],
            set_={"value": added.excluded.value},
        )
    )


async def remove_value(session: AsyncSession, note_id: UUID, field_id: UUID) -> None:
    """The caller must know the note is the owner's."""
    await session.execute(
        delete(FieldValueRow).where(
            FieldValueRow.object_id == note_id, FieldValueRow.field_id == field_id
        )
    )
