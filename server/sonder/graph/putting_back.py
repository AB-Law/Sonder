"""Takes back a "no": removes your rejection and puts what was removed back.

Only something you did reject can be put back, so this makes no new AI finding.
"""

from uuid import UUID, uuid4

from sqlalchemy import delete, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph.families import families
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
    # As ListedItem's places have it: the name the note had it by.
    as_name: str | None = None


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
            for name in dict.fromkeys(p.as_name or removed.name for p in places):
                entity_id = await _entity(
                    session, owner, removed, name, worlds[note_id]
                )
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
                    if (place.as_name or removed.name) == name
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
    names = {removed.name, *(p.as_name or removed.name for p in removed.places)}
    gone = await session.scalars(
        delete(DecisionRow)
        .where(
            DecisionRow.owner_id == owner,
            DecisionRow.note_id == note_id,
            DecisionRow.kind == removed.kind.value,
            DecisionRow.name.in_([name_key(name) for name in names]),
        )
        .returning(DecisionRow.id)
    )
    if not gone.all():
        raise NothingRejectedError(note_id)


async def _entity(
    session: AsyncSession,
    owner: AccountId,
    removed: RemovedItem,
    name: str,
    world: UUID,
) -> UUID:
    """The one it was, if other notes kept it alive, or a new one.

    A new one for another name of a merged item is merged into it again.
    """
    items = await families(session, owner)
    head = None
    if (row := items.get(removed.entity_id)) is not None and (
        row.kind == removed.kind and row.world_id == world
    ):
        member = items.named(row.id, name)
        if name_key(member.name) == name_key(name):
            return member.id
        if name_key(name) != name_key(removed.name):
            head = items.head(row.id).id
    new = EntityRow(
        id=uuid4(),
        owner_id=owner,
        kind=removed.kind.value,
        name=" ".join(name.split())[:NAME_LENGTH],
        world_id=world,
        merged_into=head,
        merged_at=None if head is None else func.now(),
    )
    session.add(new)
    await session.flush()
    return new.id
