"""Captures thoughts into the Inbox, lists them and sorts them out of it."""

from collections.abc import Awaitable, Callable
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes import (
    group_repository,
    inbox_repository,
    privacy_levels,
    repository,
    type_repository,
)
from sonder.notes.group_schemas import GroupKind, GroupNotFoundError
from sonder.notes.inbox_schemas import NotInInboxError, Sorting, WaitingThought
from sonder.notes.inbox_title import add_title
from sonder.notes.privacy_service import announce_privacy
from sonder.notes.schemas import NewNote, NoteExistsError, Version
from sonder.notes.type_schemas import NoteTypeNotFoundError
from sonder.notes.versions import create_in

# What a layer above also does with a note as it is sorted.
AlsoSorts = Callable[[AsyncSession, AccountId, UUID], Awaitable[None]]


class Inbox:
    """Captured thoughts. Every method sees only the owner's notes."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def capture(self, owner: AccountId, new: NewNote) -> Version:
        """Store a note and list it in the Inbox, both or neither.

        Sending the same one again changes nothing. A note made some other way
        is refused, so capturing never turns it into Inbox text.
        """
        async with self._database.transaction() as session:
            if await repository.lock_note(session, owner, new.note_id):
                if not await _is_waiting(session, owner, new.note_id):
                    raise NoteExistsError(new.note_id)
                return await create_in(session, owner, new)
            version = await create_in(session, owner, new)
            await inbox_repository.add(session, owner, new.note_id)
            return version

    async def waiting(self, owner: AccountId) -> list[WaitingThought]:
        """Every thought not sorted yet, newest first."""
        async with self._database.transaction() as session:
            listed = await inbox_repository.captured(session, owner)
            ids = [note_id for note_id, _ in listed]
            words = await inbox_repository.paragraphs(session, owner, ids)
        return [
            WaitingThought(
                note_id=note_id,
                words="\n".join(words.get(note_id, [])),
                captured_at=captured_at,
            )
            for note_id, captured_at in listed
        ]

    async def sort(
        self,
        owner: AccountId,
        note_id: UUID,
        sorting: Sorting,
        also: AlsoSorts | None = None,
    ) -> None:
        """Take a thought out of the Inbox: all that is asked for, or nothing."""
        async with self._database.transaction() as session:
            locked = await repository.lock_note(session, owner, note_id)
            if not locked or not await _is_waiting(session, owner, note_id):
                raise NotInInboxError(note_id)
            if sorting.title is not None:
                await add_title(session, owner, note_id, sorting.title)
            if sorting.type_id is not None:
                await _set_type(session, owner, note_id, sorting.type_id)
            if sorting.collection_id is not None:
                await _join(
                    session,
                    owner,
                    note_id,
                    GroupKind.COLLECTION,
                    sorting.collection_id,
                )
            for label_id in sorting.label_ids:
                await _join(session, owner, note_id, GroupKind.TAG, label_id)
            await _leave(session, owner, note_id)
            if also is not None:
                await also(session, owner, note_id)


async def _leave(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    """Out of the Inbox it is an ordinary note, which may change who reads it."""
    before = await privacy_levels.states(session, owner, [note_id])
    await inbox_repository.remove(session, owner, note_id)
    if await privacy_levels.states(session, owner, [note_id]) != before:
        await announce_privacy(session, owner, note_id)


async def _is_waiting(session: AsyncSession, owner: AccountId, note_id: UUID) -> bool:
    listed = frozenset({note_id})
    return bool(await inbox_repository.inbox_notes(session, owner, listed))


async def _set_type(
    session: AsyncSession, owner: AccountId, note_id: UUID, type_id: UUID
) -> None:
    if await type_repository.type_by_id(session, owner, type_id) is None:
        raise NoteTypeNotFoundError(type_id)
    await type_repository.set_type_of_note(session, owner, note_id, type_id)


async def _join(
    session: AsyncSession,
    owner: AccountId,
    note_id: UUID,
    kind: GroupKind,
    group_id: UUID,
) -> None:
    if await group_repository.group_by_id(session, owner, kind, group_id) is None:
        raise GroupNotFoundError(group_id)
    await group_repository.add_member_if_new(session, owner, group_id, note_id)
