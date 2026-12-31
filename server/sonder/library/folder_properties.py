"""Gives an imported note its tags, collections, type and field values."""

import unicodedata
from collections.abc import Mapping
from datetime import date
from uuid import UUID, uuid4

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.library.folder_labels import Labels
from sonder.library.markdown_fields import FieldValue
from sonder.notes.service import (
    FieldDefinition,
    FieldKind,
    GroupKind,
    NewGroup,
    NoteError,
    NoteGroups,
    NoteType,
    NoteTypes,
    ValueChanges,
    ensure_note_types,
)

_ISO_LENGTH = len("2026-01-31")


class Properties:
    """For one owner. `samples` says what each field holds in the whole import."""

    def __init__(
        self,
        database: Database,
        owner: AccountId,
        samples: Mapping[tuple[str, str], list[FieldValue]],
    ) -> None:
        self._database = database
        self._owner = owner
        self._samples = samples
        self._types = NoteTypes(database)
        self._groups = {kind: NoteGroups(database, kind) for kind in GroupKind}

    async def give(self, note_id: UUID, labels: Labels) -> list[str]:
        """The names of what could not be given."""
        lost: list[str] = []
        for kind, names in (
            (GroupKind.TAG, labels.tags),
            (GroupKind.COLLECTION, labels.collections),
        ):
            for name in names:
                try:
                    await self._join(kind, name, note_id)
                except (NoteError, ValueError):
                    lost.append(name)
        if labels.type_name is None:
            return lost
        try:
            note_type = await self._type(labels.type_name)
            await self._types.set_type(self._owner, note_id, note_type.id)
        except (NoteError, ValueError):
            return [*lost, labels.type_name, *labels.values]
        for name, value in labels.values.items():
            try:
                await self._set(note_id, note_type, name, value)
            except (NoteError, ValueError):
                lost.append(name)
        return lost

    async def _join(self, kind: GroupKind, name: str, note_id: UUID) -> None:
        """ "Work" and "work" are the same tag."""
        groups = self._groups[kind]
        found = next(
            (
                group
                for group in await groups.all(self._owner)
                if _key(group.name) == _key(name)
            ),
            None,
        )
        if found is None:
            found = await groups.create(self._owner, NewGroup(id=uuid4(), name=name))
        await groups.add_note(self._owner, found.id, note_id)

    async def _type(self, name: str) -> NoteType:
        async with self._database.transaction() as session:
            ids = await ensure_note_types(session, self._owner, [name])
        types = await self._types.all(self._owner)
        found = next((made for made in types if made.id == ids.get(name)), None)
        if found is None:
            raise NoteError
        return found

    async def _set(
        self, note_id: UUID, note_type: NoteType, name: str, value: FieldValue
    ) -> None:
        current = await self._type(note_type.name)
        field = next((made for made in current.fields if made.name == name), None)
        if field is None:
            kind = _kind_of(self._samples.get((note_type.name, name), [value]))
            field = FieldDefinition(id=uuid4(), name=name, kind=kind)
            await self._types.add_field(self._owner, note_type.id, field)
        fitted = str(value) if field.kind is FieldKind.TEXT else value
        changes = ValueChanges(values={field.id: fitted})
        await self._types.set_values(self._owner, note_id, changes)


def _key(name: str) -> str:
    return unicodedata.normalize("NFC", name).lower()


def _kind_of(samples: list[FieldValue]) -> FieldKind:
    """A new field is a number or a date only if every value of it is one."""
    if all(isinstance(value, int | float) for value in samples):
        return FieldKind.NUMBER
    if all(isinstance(value, str) and _is_date(value) for value in samples):
        return FieldKind.DATE
    return FieldKind.TEXT


def _is_date(value: str) -> bool:
    if len(value) != _ISO_LENGTH or value[4] != "-":
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True
