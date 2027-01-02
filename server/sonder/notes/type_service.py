"""Note types, their fields and the values notes hold in them."""

from collections.abc import Awaitable, Callable, Sequence
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes import repository, type_repository
from sonder.notes.field_values import check_value
from sonder.notes.schemas import NoteNotFoundError
from sonder.notes.type_schemas import (
    FieldDefinition,
    FieldExistsError,
    NewNoteType,
    NoteProperties,
    NoteType,
    NoteTypeExistsError,
    NoteTypeNotFoundError,
    UnknownFieldError,
    ValueChanges,
)

# What another module does as part of deleting a type.
Forgetting = Callable[[AsyncSession, AccountId, UUID], Awaitable[None]]


class NoteTypes:
    """Every method takes the owner, and sees only that account's types and notes."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def all(self, owner: AccountId) -> list[NoteType]:
        async with self._database.transaction() as session:
            return await type_repository.all_types(session, owner)

    async def create(self, owner: AccountId, new: NewNoteType) -> NoteType:
        """Sending the same type again changes nothing."""
        async with self._database.transaction() as session:
            added = await type_repository.add_type_if_new(
                session, owner, new.type_id, new.name
            )
            if added:
                for position, field in enumerate(new.fields):
                    await _add_field(session, new.type_id, position, field)
            stored = await type_repository.type_by_id(session, owner, new.type_id)
            if stored is None or not _holds(stored, new):
                raise NoteTypeExistsError(new.type_id)
            return stored

    async def rename(self, owner: AccountId, type_id: UUID, name: str) -> NoteType:
        async with self._database.transaction() as session:
            if not await type_repository.lock_type(session, owner, type_id):
                raise NoteTypeNotFoundError(type_id)
            types = await type_repository.all_types(session, owner)
            if any(t.name == name and t.id != type_id for t in types):
                raise NoteTypeExistsError(type_id)
            await type_repository.rename_type(session, owner, type_id, name)
            return await _type(session, owner, type_id)

    async def delete(
        self, owner: AccountId, type_id: UUID, also: Forgetting | None = None
    ) -> None:
        """Its notes become plain notes, and lose what its fields held.

        `also` runs in the same transaction, for what else names the type.
        """
        async with self._database.transaction() as session:
            if not await type_repository.lock_type(session, owner, type_id):
                raise NoteTypeNotFoundError(type_id)
            if also is not None:
                await also(session, owner, type_id)
            await type_repository.remove_type(session, owner, type_id)

    async def add_field(
        self, owner: AccountId, type_id: UUID, field: FieldDefinition
    ) -> NoteType:
        """Add a field after the others. Sending it again changes nothing."""
        async with self._database.transaction() as session:
            if not await type_repository.lock_type(session, owner, type_id):
                raise NoteTypeNotFoundError(type_id)
            note_type = await _type(session, owner, type_id)
            if field in note_type.fields:
                return note_type
            await _add_field(session, type_id, len(note_type.fields), field)
            return await _type(session, owner, type_id)

    async def properties(self, owner: AccountId, note_id: UUID) -> NoteProperties:
        async with self._database.transaction() as session:
            await _lock_note(session, owner, note_id)
            return await _properties(session, owner, note_id)

    async def set_type(
        self, owner: AccountId, note_id: UUID, type_id: UUID | None
    ) -> NoteProperties:
        """The text is not touched, and earlier values are kept."""
        async with self._database.transaction() as session:
            await _lock_note(session, owner, note_id)
            if type_id is not None:
                await _type(session, owner, type_id)
            await type_repository.set_type_of_note(session, owner, note_id, type_id)
            return await _properties(session, owner, note_id)

    async def set_values(
        self, owner: AccountId, note_id: UUID, changes: ValueChanges
    ) -> NoteProperties:
        """Change all of the values given, or none if one is refused."""
        async with self._database.transaction() as session:
            await _lock_note(session, owner, note_id)
            await _change_values(session, owner, note_id, changes)
            return await _properties(session, owner, note_id)


async def ensure_note_types(
    session: AsyncSession, owner: AccountId, names: Sequence[str]
) -> dict[str, UUID]:
    """The owner's type of each name, made with no fields if there is none."""
    for name in names:
        await type_repository.add_type_if_new(session, owner, uuid4(), name)
    types = await type_repository.all_types(session, owner)
    return {found.name: found.id for found in types if found.name in names}


async def lock_note_types(session: AsyncSession, owner: AccountId) -> set[UUID]:
    """The owner's types, which stay until the caller's transaction ends."""
    return await type_repository.lock_types(session, owner)


async def _lock_note(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """The type cannot change while its values are read or written."""
    if not await repository.lock_note(session, owner, note_id):
        raise NoteNotFoundError(note_id)


async def _type(session: AsyncSession, owner: AccountId, type_id: UUID) -> NoteType:
    note_type = await type_repository.type_by_id(session, owner, type_id)
    if note_type is None:
        raise NoteTypeNotFoundError(type_id)
    return note_type


async def _add_field(
    session: AsyncSession, type_id: UUID, position: int, field: FieldDefinition
) -> None:
    if not await type_repository.add_field_if_new(session, type_id, position, field):
        raise FieldExistsError(field.id)


def _holds(stored: NoteType, sent: NewNoteType) -> bool:
    """Fields added since the type was sent do not make it a different one."""
    return stored.name == sent.name and all(
        field in stored.fields for field in sent.fields
    )


async def _change_values(
    session: AsyncSession, owner: AccountId, note_id: UUID, changes: ValueChanges
) -> None:
    type_id = await type_repository.type_of_note(session, owner, note_id)
    types = await type_repository.all_types(session, owner)
    fields = {
        field.id: field
        for note_type in types
        if note_type.id == type_id
        for field in note_type.fields
    }
    for field_id, value in changes.values.items():
        field = fields.get(field_id)
        if field is None:
            raise UnknownFieldError(field_id)
        if value is None:
            await type_repository.remove_value(session, note_id, field_id)
        else:
            check_value(field, value)
            await type_repository.set_value(session, note_id, field_id, value)


async def _properties(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> NoteProperties:
    type_id = await type_repository.type_of_note(session, owner, note_id)
    values = await type_repository.values_of_note(session, owner, note_id, type_id)
    return NoteProperties(note_id=note_id, type_id=type_id, values=values)
