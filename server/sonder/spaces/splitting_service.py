"""The public side of splitting: keeps a space separate, copying as chosen.

All of it happens, or none. See separate_worlds.md.
"""

from collections.abc import Awaitable, Callable, Collection, Mapping
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes.service import ParagraphKey, copy_note, lock_note
from sonder.spaces import repository, split_repository
from sonder.spaces.schemas import Space, SpaceNotFoundError
from sonder.spaces.separation import LinkedOutside, Worlds
from sonder.spaces.split_schemas import Split, SplitChoice

__all__ = ["CopyLinks", "Split", "SplitChoice", "Splitting"]

# Copies the links of copied notes: owner, old ID to new, the notes that will be
# together and the copies' paragraphs. The graph module does it, and is in this
# module's layer, so it is handed in.
CopyLinks = Callable[
    [
        AsyncSession,
        AccountId,
        Mapping[UUID, UUID],
        Collection[UUID],
        Collection[ParagraphKey],
    ],
    Awaitable[None],
]


class Splitting:
    def __init__(
        self, database: Database, linked_outside: LinkedOutside, copy_links: CopyLinks
    ) -> None:
        self._database = database
        self._worlds = Worlds(linked_outside)
        self._copy_links = copy_links

    async def split(self, owner: AccountId, space_id: UUID, split: Split) -> Space:
        """Copy and take out as chosen, then keep the space separate.

        If a note would still be shared, it is listed and nothing changes.
        A space that is already separate is left as it is, so a request sent
        twice makes one set of copies.
        """
        async with self._database.transaction() as session:
            space = await repository.lock_space(session, owner, space_id)
            if space is None:
                raise SpaceNotFoundError(space_id)
            if not space.kept_separate:
                await self._apply(session, owner, space, split)
                await self._worlds.separate(session, owner, space)
            stored = await repository.space_by_id(session, owner, space_id)
            # It is locked, so it is still there.
            return stored or space

    async def _apply(
        self, session: AsyncSession, owner: AccountId, space: Space, split: Split
    ) -> None:
        rows = await repository.members(session, owner, space.id)
        members = frozenset(row.object_id for row in rows)
        # In the order separating locks them, so two cannot wait for each other.
        for note_id in sorted(members):
            await lock_note(session, owner, note_id)
        # A choice for a note that has left the space since is nothing to do.
        chosen = {key: value for key, value in split.choices.items() if key in members}
        for note_id, choice in chosen.items():
            if choice is SplitChoice.TAKE_OUT:
                await repository.remove_member(session, owner, space.id, note_id)
        copies = {
            note_id: uuid4()
            for note_id, choice in chosen.items()
            if choice is SplitChoice.COPY
        }
        together = (members - chosen.keys()) | frozenset(copies.values())
        await self._copy(session, owner, space.id, copies, together)

    async def _copy(
        self,
        session: AsyncSession,
        owner: AccountId,
        space_id: UUID,
        copies: Mapping[UUID, UUID],
        together: frozenset[UUID],
    ) -> None:
        paragraphs: set[ParagraphKey] = set()
        for note_id, new_id in copies.items():
            paragraphs |= await copy_note(session, owner, note_id, copies)
            await split_repository.replace_member(
                session, owner, space_id, note_id, new_id
            )
        await self._copy_links(session, owner, copies, together, paragraphs)
