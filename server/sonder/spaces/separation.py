"""Separate worlds: what goes into one, and what must be split first.

Every function runs in the caller's transaction and is limited to one owner.
The caller locks the space first. The database refuses whatever slips past.
"""

from collections.abc import Awaitable, Callable
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.service import (
    MAIN_WORLD_ID,
    NoteNotFoundError,
    first_words,
    journal_notes_in,
    lock_note,
    move_to_world,
    worlds_of,
)
from sonder.spaces import repository
from sonder.spaces.schemas import (
    NoteInAnotherWorldError,
    NoteStillLinkedError,
    SeparateSpaceHasNotesError,
    SharedNote,
    SharedNotesError,
    SharedReason,
    Space,
)

# Which of a group of notes are linked to a note outside it. The graph module
# answers this, and is in this module's layer, so the answer is handed in.
LinkedOutside = Callable[
    [AsyncSession, AccountId, frozenset[UUID]], Awaitable[frozenset[UUID]]
]


class Worlds:
    """Moves notes into and out of the worlds of separate spaces."""

    def __init__(self, linked_outside: LinkedOutside) -> None:
        self._linked_outside = linked_outside

    async def separate(
        self, session: AsyncSession, owner: AccountId, space: Space
    ) -> None:
        """Give the space its own world, or list what is shared and change nothing."""
        if space.kept_separate:
            return
        rows = await repository.members(session, owner, space.id)
        ids = frozenset(row.object_id for row in rows)
        # Always in the same order, so two of these cannot wait for each other.
        for note_id in sorted(ids):
            await lock_note(session, owner, note_id)
        await self._require_unshared(session, owner, space.id, ids)
        await repository.set_kept_separate(session, owner, space.id)
        await move_to_world(session, owner, ids, space.id)

    async def join(
        self, session: AsyncSession, owner: AccountId, space: Space, note_id: UUID
    ) -> None:
        """Ready a note to be put in the space. It moves to a separate one's world."""
        world = await _world_of_locked(session, owner, note_id)
        if world == _world(space):
            return
        if world != MAIN_WORLD_ID or not space.kept_separate:
            raise NoteInAnotherWorldError(note_id)
        ids = frozenset({note_id})
        await self._require_unshared(session, owner, space.id, ids)
        await move_to_world(session, owner, ids, space.id)

    async def leave(
        self, session: AsyncSession, owner: AccountId, space: Space, note_id: UUID
    ) -> None:
        """Ready a note to be taken out. It goes back to real life if unlinked."""
        if not space.kept_separate:
            return
        if not await lock_note(session, owner, note_id):
            return
        if (await worlds_of(session, owner, [note_id]))[note_id] != space.id:
            return
        if await self._linked_outside(session, owner, frozenset({note_id})):
            raise NoteStillLinkedError(note_id)
        await move_to_world(session, owner, [note_id], MAIN_WORLD_ID)

    async def _require_unshared(
        self,
        session: AsyncSession,
        owner: AccountId,
        space_id: UUID,
        ids: frozenset[UUID],
    ) -> None:
        found = {
            SharedReason.OTHER_SPACE: await repository.in_other_spaces(
                session, owner, space_id, ids
            ),
            SharedReason.JOURNAL: await journal_notes_in(session, owner, ids),
            SharedReason.LINKED: await self._linked_outside(session, owner, ids),
        }
        shared = sorted({note_id for notes in found.values() for note_id in notes})
        if not shared:
            return
        names = await first_words(session, owner, shared)
        raise SharedNotesError(
            tuple(
                SharedNote(
                    id=note_id,
                    name=names.get(note_id, ""),
                    reasons=tuple(
                        reason for reason, notes in found.items() if note_id in notes
                    ),
                )
                for note_id in shared
            )
        )


async def require_empty_world(
    session: AsyncSession, owner: AccountId, space: Space
) -> None:
    """Removing a separate space would leave its notes in a world with no space."""
    if space.kept_separate and await repository.members(session, owner, space.id):
        raise SeparateSpaceHasNotesError(space.id)


def _world(space: Space) -> UUID:
    return space.id if space.kept_separate else MAIN_WORLD_ID


async def _world_of_locked(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> UUID:
    if not await lock_note(session, owner, note_id):
        raise NoteNotFoundError(note_id)
    return (await worlds_of(session, owner, [note_id]))[note_id]
