"""The public side of the spaces module."""

from collections.abc import Awaitable, Callable, Collection
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes.service import (
    NoteList,
    NoteNotFoundError,
    NoteReferences,
    NoteTypes,
    lock_note,
)
from sonder.spaces import repository
from sonder.spaces.archive import (
    forget_note,
    holds_spaces,
    read_spaces_archive,
    restore_spaces_archive,
)
from sonder.spaces.overview import fill_blocks
from sonder.spaces.schemas import (
    ArchivedSpace,
    ArchivedSpaceMember,
    Arrangement,
    Block,
    BlockNote,
    NewSpace,
    NoteInAnotherWorldError,
    NoteStillLinkedError,
    OverviewBlock,
    Renaming,
    SeparateSpaceHasNotesError,
    SharedNote,
    SharedNotesError,
    SharedReason,
    Space,
    SpaceError,
    SpaceExistsError,
    SpaceNote,
    SpaceNotFoundError,
    Switches,
    TemplateName,
    UnknownBlockTypeError,
)
from sonder.spaces.separation import LinkedOutside, Worlds, require_empty_world
from sonder.spaces.status_schemas import NoteStatus
from sonder.spaces.statuses import LabelledStatus, StatusChange, Statuses
from sonder.spaces.templates import from_template
from sonder.spaces.timeline_schemas import (
    ArchivedTimelineSpace,
    CircularOrderError,
    EventDetails,
    EventNotFoundError,
    EventPlacesOthersError,
    NoteNotInSpaceError,
    Placement,
    Side,
    TimelineEvent,
)
from sonder.spaces.timeline_service import Timeline

__all__ = [
    "ArchivedSpace",
    "ArchivedSpaceMember",
    "ArchivedTimelineSpace",
    "Arrangement",
    "Block",
    "BlockNote",
    "CircularOrderError",
    "EventDetails",
    "EventNotFoundError",
    "EventPlacesOthersError",
    "JoinsSpace",
    "LabelledStatus",
    "LinkedOutside",
    "NewSpace",
    "NoteInAnotherWorldError",
    "NoteNotInSpaceError",
    "NoteStatus",
    "NoteStillLinkedError",
    "OverviewBlock",
    "Placement",
    "Renaming",
    "SeparateSpaceHasNotesError",
    "SharedNote",
    "SharedNotesError",
    "SharedReason",
    "Side",
    "Space",
    "SpaceError",
    "SpaceExistsError",
    "SpaceNotFoundError",
    "SpaceNote",
    "Spaces",
    "StatusChange",
    "Statuses",
    "Switches",
    "TemplateName",
    "Timeline",
    "TimelineEvent",
    "UnknownBlockTypeError",
    "forget_note",
    "holds_spaces",
    "read_spaces_archive",
    "restore_spaces_archive",
]


# Puts a note in a space, inside the caller's transaction.
JoinsSpace = Callable[[AsyncSession, AccountId, UUID], Awaitable[None]]


class Spaces:
    """The owner's spaces. Nothing here changes a note's words or removes one."""

    def __init__(self, database: Database, linked_outside: LinkedOutside) -> None:
        self._database = database
        self._worlds = Worlds(linked_outside)
        self._notes = NoteReferences(database)
        self._note_list = NoteList(database)
        self._note_types = NoteTypes(database)

    async def all(self, owner: AccountId) -> list[Space]:
        async with self._database.transaction() as session:
            rows = await repository.space_rows(session, owner)
            return [repository.to_space(row) for row in rows]

    async def get(self, owner: AccountId, space_id: UUID) -> Space:
        async with self._database.transaction() as session:
            return await _space(session, owner, space_id)

    async def create(self, owner: AccountId, new: NewSpace) -> Space:
        """Make a space from a template. Sending it again changes nothing.

        A note type the template names is made if the owner has none of that name.
        """
        async with self._database.transaction() as session:
            space = await from_template(session, owner, new)
            if await repository.add_space_if_new(session, owner, space):
                return space
            stored = await repository.space_by_id(session, owner, new.id)
            if stored is None or (stored.name, stored.template) != (
                new.name,
                new.template,
            ):
                # Raising also undoes any type made above.
                raise SpaceExistsError(new.id)
            return stored

    async def rename(
        self, owner: AccountId, space_id: UUID, renaming: Renaming
    ) -> Space:
        async with self._database.transaction() as session:
            await _space(session, owner, space_id)
            await repository.set_name(session, owner, space_id, renaming.name)
            return await _space(session, owner, space_id)

    async def switch(
        self, owner: AccountId, space_id: UUID, switches: Switches
    ) -> Space:
        async with self._database.transaction() as session:
            await _space(session, owner, space_id)
            await repository.set_switches(session, owner, space_id, switches)
            return await _space(session, owner, space_id)

    async def arrange(
        self, owner: AccountId, space_id: UUID, arrangement: Arrangement
    ) -> Space:
        """Replace the overview blocks: how one is added, removed or moved."""
        # Types are never deleted, so this answer stays true.
        own = {note_type.id for note_type in await self._note_types.all(owner)}
        async with self._database.transaction() as session:
            await _locked_space(session, owner, space_id)
            if not {block.note_type_id for block in arrangement.blocks} <= own:
                raise UnknownBlockTypeError
            await repository.set_blocks(session, owner, space_id, arrangement.blocks)
            return await _space(session, owner, space_id)

    async def overview(self, owner: AccountId, space_id: UUID) -> list[OverviewBlock]:
        """The blocks in order, each with this space's notes of its type."""
        async with self._database.transaction() as session:
            space = await _space(session, owner, space_id)
            rows = await repository.members(session, owner, space_id)
        ids = [row.object_id for row in rows]
        notes = await self._note_list.summaries(owner, ids)
        types = await self._note_types.all(owner)
        statuses = (
            {row.object_id: NoteStatus(row.status) for row in rows}
            if space.switches.status
            else {}
        )
        return fill_blocks(space.blocks, types, ids, notes, statuses)

    async def keep_separate(self, owner: AccountId, space_id: UUID) -> Space:
        """Give the space its own world. Shared notes are listed, and it is refused."""
        async with self._database.transaction() as session:
            space = await _locked_space(session, owner, space_id)
            await self._worlds.separate(session, owner, space)
            return await _space(session, owner, space_id)

    async def remove(self, owner: AccountId, space_id: UUID) -> None:
        """The notes and note types stay. A separate space must hold no notes."""
        async with self._database.transaction() as session:
            space = await _locked_space(session, owner, space_id)
            await require_empty_world(session, owner, space)
            await repository.remove_space(session, owner, space_id)

    async def add_note(
        self, owner: AccountId, space_id: UUID, note_id: UUID, *, move: bool = False
    ) -> None:
        """A note can be in several shared spaces. Adding it again changes nothing.

        With `move`, a separate space takes the note out of its other spaces first.
        """
        async with self._database.transaction() as session:
            await self._add(session, owner, space_id, note_id, move=move)

    def joining(self, space_id: UUID) -> JoinsSpace:
        """`add_note` as a step of another module's transaction."""

        async def join(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
            await self._add(session, owner, space_id, note_id, move=False)

        return join

    async def _add(
        self,
        session: AsyncSession,
        owner: AccountId,
        space_id: UUID,
        note_id: UUID,
        *,
        move: bool,
    ) -> None:
        space = await _space(session, owner, space_id)
        if move and space.kept_separate:
            await _require_note(session, owner, note_id)
            await repository.leave_other_spaces(session, owner, space_id, note_id)
        await self._worlds.join(session, owner, space, note_id)
        await repository.add_member_if_new(session, owner, space_id, note_id)

    async def remove_note(
        self, owner: AccountId, space_id: UUID, note_id: UUID
    ) -> None:
        """The note stays. Removing one that is not in the space changes nothing."""
        async with self._database.transaction() as session:
            space = await _space(session, owner, space_id)
            await self._worlds.leave(session, owner, space, note_id)
            await repository.remove_member(session, owner, space_id, note_id)

    async def notes(self, owner: AccountId, space_id: UUID) -> list[SpaceNote]:
        """In the order they were added."""
        async with self._database.transaction() as session:
            await _space(session, owner, space_id)
            rows = await repository.members(session, owner, space_id)
        ids = [row.object_id for row in rows]
        names = await self._notes.names(owner, ids)
        # A note deleted since the list was read has no name to give.
        return [SpaceNote(id=key, name=names[key]) for key in ids if key in names]

    async def names_by_note(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> dict[UUID, tuple[str, ...]]:
        """The names of each note's spaces. A note in none is left out."""
        async with self._database.transaction() as session:
            return await repository.space_names(session, owner, note_ids)

    async def of_note(self, owner: AccountId, note_id: UUID) -> list[Space]:
        async with self._database.transaction() as session:
            await _require_note(session, owner, note_id)
            return await repository.spaces_of_note(session, owner, note_id)


async def _space(session: AsyncSession, owner: AccountId, space_id: UUID) -> Space:
    space = await repository.space_by_id(session, owner, space_id)
    if space is None:
        raise SpaceNotFoundError(space_id)
    return space


async def _locked_space(
    session: AsyncSession, owner: AccountId, space_id: UUID
) -> Space:
    space = await repository.lock_space(session, owner, space_id)
    if space is None:
        raise SpaceNotFoundError(space_id)
    return space


async def _require_note(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    if not await lock_note(session, owner, note_id):
        raise NoteNotFoundError(note_id)
