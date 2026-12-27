"""Tags and collections, and the notes in them."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes import group_repository, repository
from sonder.notes.group_schemas import (
    Group,
    GroupedNote,
    GroupExistsError,
    GroupKind,
    GroupNotFoundError,
    NewGroup,
)
from sonder.notes.references import first_words
from sonder.notes.schemas import NoteNotFoundError


class NoteGroups:
    """The owner's groups of one kind. Nothing here changes or removes a note."""

    def __init__(self, database: Database, kind: GroupKind) -> None:
        self._database = database
        self._kind = kind

    async def all(self, owner: AccountId) -> list[Group]:
        async with self._database.transaction() as session:
            return await group_repository.all_groups(session, owner, self._kind)

    async def create(self, owner: AccountId, new: NewGroup) -> Group:
        """Sending the same one again changes nothing."""
        wanted = Group(id=new.id, name=new.name)
        async with self._database.transaction() as session:
            await group_repository.add_group_if_new(session, owner, self._kind, wanted)
            stored = await group_repository.group_by_id(
                session, owner, self._kind, new.id
            )
            if stored != wanted:
                raise GroupExistsError(new.id)
            return wanted

    async def remove(self, owner: AccountId, group_id: UUID) -> None:
        """The notes stay."""
        async with self._database.transaction() as session:
            if not await group_repository.remove_group(
                session, owner, self._kind, group_id
            ):
                raise GroupNotFoundError(group_id)

    async def add_note(self, owner: AccountId, group_id: UUID, note_id: UUID) -> None:
        """Adding it again changes nothing."""
        async with self._database.transaction() as session:
            await self._require_group(session, owner, group_id)
            await _require_note(session, owner, note_id)
            await group_repository.add_member_if_new(session, owner, group_id, note_id)

    async def remove_note(
        self, owner: AccountId, group_id: UUID, note_id: UUID
    ) -> None:
        """The note stays. Removing one that is not in the group changes nothing."""
        async with self._database.transaction() as session:
            await self._require_group(session, owner, group_id)
            await group_repository.remove_member(session, owner, group_id, note_id)

    async def notes(self, owner: AccountId, group_id: UUID) -> list[GroupedNote]:
        """In the order they were added."""
        async with self._database.transaction() as session:
            await self._require_group(session, owner, group_id)
            ids = await group_repository.member_ids(session, owner, group_id)
            names = await first_words(session, owner, ids)
        return [GroupedNote(id=key, name=names.get(key, "")) for key in ids]

    async def of_note(self, owner: AccountId, note_id: UUID) -> list[Group]:
        async with self._database.transaction() as session:
            await _require_note(session, owner, note_id)
            return await group_repository.groups_of_note(
                session, owner, self._kind, note_id
            )

    async def _require_group(
        self, session: AsyncSession, owner: AccountId, group_id: UUID
    ) -> None:
        found = await group_repository.group_by_id(session, owner, self._kind, group_id)
        if found is None:
            raise GroupNotFoundError(group_id)


async def _require_note(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    if not await repository.lock_note(session, owner, note_id):
        raise NoteNotFoundError(note_id)
