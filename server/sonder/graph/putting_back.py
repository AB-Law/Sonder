"""Takes back a "no": removes your rejection and puts what was removed back.

Only something you did reject can be put back, so this makes no new AI finding.
"""

from uuid import UUID, uuid4

from sqlalchemy import delete, or_
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import found_repository
from sonder.graph.found_rules import name_key
from sonder.graph.found_schemas import (
    NAME_LENGTH,
    FoundKind,
    FoundNoteNotFoundError,
    NothingRejectedError,
)
from sonder.graph.found_tables import DecisionRow, EntityRow, MentionRow
from sonder.graph.schemas import Frozen, LinkKind, Origin, ReviewState
from sonder.graph.tables import LinkRow
from sonder.notes.service import NoteReferences, lock_note


class RemovedLink(Frozen):
    to_note_id: UUID
    kind: LinkKind
    passage_id: UUID | None


class RemovedPlace(Frozen):
    passage_id: UUID
    quote: str


class RemovedItem(Frozen):
    entity_id: UUID
    kind: FoundKind
    name: str
    places: tuple[RemovedPlace, ...]


class PuttingBack:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def link(self, owner: AccountId, note_id: UUID, removed: RemovedLink) -> None:
        """Raises FoundNoteNotFoundError or NothingRejectedError."""
        ends = {note_id, removed.to_note_id}
        worlds = await self._notes.worlds(owner, ends)
        if len(worlds) != len(ends) or len(set(worlds.values())) > 1:
            raise FoundNoteNotFoundError(note_id)
        async with self._database.transaction() as session:
            await _lock(session, owner, note_id)
            await _take_back_link(session, owner, note_id, removed.to_note_id)
            session.add(
                LinkRow(
                    id=uuid4(),
                    owner_id=owner,
                    from_id=note_id,
                    to_id=removed.to_note_id,
                    passage_id=removed.passage_id,
                    kind=removed.kind.value,
                    origin=Origin.AI.value,
                    review_state=ReviewState.ACCEPTED.value,
                )
            )

    async def item(self, owner: AccountId, note_id: UUID, removed: RemovedItem) -> None:
        """Places whose words have since gone are left out.

        Raises FoundNoteNotFoundError or NothingRejectedError.
        """
        worlds = await self._notes.worlds(owner, [note_id])
        texts = await self._notes.paragraph_texts(
            owner, {(note_id, place.passage_id) for place in removed.places}
        )
        async with self._database.transaction() as session:
            await _lock(session, owner, note_id)
            await _take_back_item(session, owner, note_id, removed)
            places = [
                place
                for place in removed.places
                if place.quote
                and place.quote in texts.get((note_id, place.passage_id), "")
            ]
            if not places:
                return
            entity_id = await _entity(session, owner, removed, worlds[note_id])
            session.add_all(
                MentionRow(
                    id=uuid4(),
                    owner_id=owner,
                    entity_id=entity_id,
                    note_id=note_id,
                    passage_id=place.passage_id,
                    quote=place.quote,
                )
                for place in places
            )


async def _lock(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    if not await lock_note(session, owner, note_id):
        raise FoundNoteNotFoundError(note_id)


async def _take_back_link(
    session: AsyncSession, owner: AccountId, one: UUID, other: UUID
) -> None:
    gone = await session.scalars(
        delete(DecisionRow)
        .where(
            DecisionRow.owner_id == owner,
            or_(
                (DecisionRow.note_id == one) & (DecisionRow.other_note_id == other),
                (DecisionRow.note_id == other) & (DecisionRow.other_note_id == one),
            ),
        )
        .returning(DecisionRow.id)
    )
    if not gone.all():
        raise NothingRejectedError(one)


async def _take_back_item(
    session: AsyncSession, owner: AccountId, note_id: UUID, removed: RemovedItem
) -> None:
    gone = await session.scalars(
        delete(DecisionRow)
        .where(
            DecisionRow.owner_id == owner,
            DecisionRow.note_id == note_id,
            DecisionRow.kind == removed.kind.value,
            DecisionRow.name == name_key(removed.name),
        )
        .returning(DecisionRow.id)
    )
    if not gone.all():
        raise NothingRejectedError(note_id)


async def _entity(
    session: AsyncSession, owner: AccountId, removed: RemovedItem, world: UUID
) -> UUID:
    """The item it was, if other notes kept it alive, or a new one."""
    row = await found_repository.entity(session, owner, removed.entity_id)
    if (
        row is not None
        and row.kind == removed.kind
        and row.world_id == world
        and name_key(row.name) == name_key(removed.name)
    ):
        return row.id
    new = EntityRow(
        id=uuid4(),
        owner_id=owner,
        kind=removed.kind.value,
        name=" ".join(removed.name.split())[:NAME_LENGTH],
        world_id=world,
    )
    session.add(new)
    await session.flush()
    return new.id
