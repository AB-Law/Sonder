"""Merging found items and splitting them, by hand or from an answer.

A merge moves no mention: it only points one item at another, so splitting them
puts every mention back with whom it was.
"""

from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import found_repository
from sonder.graph.families import families
from sonder.graph.found_schemas import FoundAcrossWorldsError
from sonder.graph.found_tables import EntityRow, MentionRow
from sonder.graph.suggestion_schemas import (
    CannotMergeError,
    CannotSplitError,
    EntityNotFoundError,
    SuggestionState,
)
from sonder.graph.suggestion_tables import SuggestionRow


class Merging:
    """Every method takes the owner, and sees that owner's things only."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def merge(self, owner: AccountId, keep_id: UUID, other_id: UUID) -> None:
        """Make `other` part of `keep`, under the name of `keep`.

        Raises EntityNotFoundError, CannotMergeError or FoundAcrossWorldsError.
        """
        async with self._database.transaction() as session:
            await merge_in(session, owner, keep_id, other_id)

    async def split_apart(self, owner: AccountId, entity_id: UUID) -> None:
        """Undo the merge that made this item part of another."""
        async with self._database.transaction() as session:
            row = await _existing(session, owner, entity_id)
            if row.merged_into is None:
                raise CannotSplitError(entity_id)
            row.merged_into = row.merged_at = None

    async def split(
        self, owner: AccountId, entity_id: UUID, note_ids: frozenset[UUID]
    ) -> UUID:
        """Say that these notes mean someone or something else of the same name.

        Their mentions move to a new item, whose ID is returned. Merging the
        two again takes it back.
        """
        async with self._database.transaction() as session:
            await _existing(session, owner, entity_id)
            items = await families(session, owner)
            members = {x.id for x in items.members(entity_id)}
            mentions = [
                m
                for m in await found_repository.all_mentions(session, owner)
                if m.entity_id in members
            ]
            held = {m.note_id for m in mentions}
            if not note_ids or not note_ids < held:
                raise CannotSplitError(entity_id)
            moved = [m for m in mentions if m.note_id in note_ids]
            return await _part(session, owner, items.head(entity_id), moved)


async def merge_in(
    session: AsyncSession, owner: AccountId, keep_id: UUID, other_id: UUID
) -> UUID:
    """In the caller's transaction. Returns the item that was merged in."""
    await _existing(session, owner, keep_id)
    await _existing(session, owner, other_id)
    items = await families(session, owner)
    keep, other = items.head(keep_id), items.head(other_id)
    if keep.world_id != other.world_id:
        # The database refuses it too. This says why.
        raise FoundAcrossWorldsError
    if keep.id == other.id or keep.kind != other.kind:
        raise CannotMergeError(other_id)
    other.merged_into = keep.id
    other.merged_at = await session.scalar(select(func.now()))
    await session.flush()
    return other.id


async def _existing(
    session: AsyncSession, owner: AccountId, entity_id: UUID
) -> EntityRow:
    row = await found_repository.entity(session, owner, entity_id)
    if row is None:
        raise EntityNotFoundError(entity_id)
    return row


async def _part(
    session: AsyncSession, owner: AccountId, head: EntityRow, moved: list[MentionRow]
) -> UUID:
    new = EntityRow(
        id=uuid4(),
        owner_id=owner,
        kind=head.kind,
        name=head.name,
        world_id=head.world_id,
    )
    session.add(new)
    await session.flush()
    # Each note is remembered as "not the same", so that nothing asks again.
    for note_id, mention in {m.note_id: m for m in moved}.items():
        session.add(_not_the_same(owner, note_id, mention, head))
    for mention in moved:
        mention.entity_id = new.id
    await session.flush()
    await found_repository.drop_unmentioned(session, owner)
    return new.id


def _not_the_same(
    owner: AccountId, note_id: UUID, mention: MentionRow, head: EntityRow
) -> SuggestionRow:
    return SuggestionRow(
        id=uuid4(),
        owner_id=owner,
        note_id=note_id,
        passage_id=mention.passage_id,
        kind=head.kind,
        name=head.name,
        quote=mention.quote,
        target_entity_id=head.id,
        state=SuggestionState.REJECTED.value,
        decided_at=func.now(),
    )
