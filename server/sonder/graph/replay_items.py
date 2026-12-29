"""Keeps the items you made decisions about, through a switch of result sets.

An item you merged, or answered a question about, stays the item it was: it
takes over what the new set found under the same name in the same notes. See
result_sets.md.
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import found_repository
from sonder.graph.families import Families, families
from sonder.graph.found_rules import name_key
from sonder.graph.found_tables import EntityRow, MentionRow
from sonder.graph.suggestion_schemas import SuggestionState
from sonder.graph.suggestion_tables import SuggestionRow
from sonder.notes.service import NoteReferences

# A note and the name key it has an item by.
Key = tuple[UUID, str]


@dataclass(frozen=True)
class OldEntity:
    id: UUID
    kind: str
    name: str
    world_id: UUID
    split_from: UUID | None
    merged_into: UUID | None
    merged_at: datetime | None
    created_at: datetime


@dataclass(frozen=True)
class OldMention:
    id: UUID
    entity_id: UUID
    note_id: UUID
    passage_id: UUID
    quote: str
    created_at: datetime


@dataclass(frozen=True)
class Decided:
    """The items you decided about, and where they were mentioned."""

    entities: tuple[OldEntity, ...] = ()
    # Only those whose words are still in the note.
    mentions: tuple[OldMention, ...] = ()


# Where each of the new set's items went: it now is one you had.
Moved = dict[UUID, UUID]


async def remember_items(
    session: AsyncSession, database: Database, owner: AccountId
) -> Decided:
    entities = await session.scalars(
        select(EntityRow).where(EntityRow.owner_id == owner, EntityRow.set_id.is_(None))
    )
    items = Families(entities.all())
    mentions = (
        await session.scalars(
            select(MentionRow).where(
                MentionRow.owner_id == owner, MentionRow.set_id.is_(None)
            )
        )
    ).all()
    chosen = await _chosen(session, owner, items, mentions)
    kept = [x for x in mentions if x.entity_id in chosen]
    texts = await NoteReferences(database).paragraph_texts(
        owner, {(x.note_id, x.passage_id) for x in kept}
    )
    return Decided(
        entities=tuple(
            _old_entity(row) for key in chosen if (row := items.get(key)) is not None
        ),
        mentions=tuple(
            OldMention(
                x.id, x.entity_id, x.note_id, x.passage_id, x.quote, x.created_at
            )
            for x in kept
            if x.quote in texts.get((x.note_id, x.passage_id), "")
        ),
    )


def _old_entity(row: EntityRow) -> OldEntity:
    return OldEntity(
        row.id,
        row.kind,
        row.name,
        row.world_id,
        row.split_from,
        row.merged_into,
        row.merged_at,
        row.created_at,
    )


async def _chosen(
    session: AsyncSession,
    owner: AccountId,
    items: Families,
    mentions: Sequence[MentionRow],
) -> set[UUID]:
    """Every member of each family you merged or answered a question about."""
    merged = {x.entity_id for x in mentions if len(items.members(x.entity_id)) > 1}
    rows = await session.scalars(
        select(SuggestionRow).where(
            SuggestionRow.owner_id == owner,
            SuggestionRow.set_id.is_(None),
            SuggestionRow.state != SuggestionState.OPEN.value,
        )
    )
    for row in rows:
        if row.target_entity_id is None or items.get(row.target_entity_id) is None:
            continue
        merged.add(row.target_entity_id)
        # And the item the note's own name stood for, which you kept apart or joined.
        merged |= {
            x.entity_id
            for x in mentions
            if x.note_id == row.note_id and _named(items, x.entity_id, row)
        }
    return {member.id for one in merged for member in items.members(one)}


def _named(items: Families, entity_id: UUID, row: SuggestionRow) -> bool:
    entity = items.get(entity_id)
    return (
        entity is not None
        and entity.kind == row.kind
        and name_key(entity.name) == name_key(row.name)
    )


async def replay_items(session: AsyncSession, owner: AccountId, old: Decided) -> Moved:
    """Returns the new items that turned out to be ones you had."""
    if not old.entities:
        return {}
    await _put_back(session, owner, old.entities)
    took = await _take_over(session, owner, old)
    await _add_missing(session, owner, old)
    return await _move_the_rest(session, owner, took)


async def _put_back(
    session: AsyncSession, owner: AccountId, entities: tuple[OldEntity, ...]
) -> None:
    rows = {
        x.id: EntityRow(
            id=x.id,
            owner_id=owner,
            kind=x.kind,
            name=x.name,
            world_id=x.world_id,
            split_from=x.split_from,
            created_at=x.created_at,
        )
        for x in entities
    }
    session.add_all(rows.values())
    await session.flush()
    # Merged once all are there.
    for x in entities:
        rows[x.id].merged_into, rows[x.id].merged_at = x.merged_into, x.merged_at
    await session.flush()


def _keys(old: Decided) -> dict[tuple[str, UUID, Key], UUID]:
    """Which of your items a kind, world, note and name stood for."""
    entities = {x.id: x for x in old.entities}
    found: dict[tuple[str, UUID, Key], UUID] = {}
    for mention in old.mentions:
        x = entities[mention.entity_id]
        found[x.kind, x.world_id, (mention.note_id, name_key(x.name))] = x.id
    return found


async def _take_over(
    session: AsyncSession, owner: AccountId, old: Decided
) -> dict[UUID, Counter[UUID]]:
    """How many mentions of each new item went to each of yours."""
    keys = _keys(old)
    yours = {x.id for x in old.entities}
    items = await families(session, owner)
    took: dict[UUID, Counter[UUID]] = {}
    for mention in await found_repository.all_mentions(session, owner):
        new = items.get(mention.entity_id)
        if new is None or new.id in yours:
            continue
        key = (new.kind, new.world_id, (mention.note_id, name_key(new.name)))
        if (target := keys.get(key)) is not None:
            took.setdefault(new.id, Counter())[target] += 1
            mention.entity_id = target
    await session.flush()
    return took


async def _add_missing(session: AsyncSession, owner: AccountId, old: Decided) -> None:
    """What the new set did not find of your items, while its words are there."""
    there = {
        (x.entity_id, x.passage_id, x.quote)
        for x in await found_repository.all_mentions(session, owner)
    }
    session.add_all(
        MentionRow(
            id=x.id,
            owner_id=owner,
            entity_id=x.entity_id,
            note_id=x.note_id,
            passage_id=x.passage_id,
            quote=x.quote,
            created_at=x.created_at,
        )
        for x in old.mentions
        if (x.entity_id, x.passage_id, x.quote) not in there
    )
    await session.flush()


async def _move_the_rest(
    session: AsyncSession, owner: AccountId, took: dict[UUID, Counter[UUID]]
) -> Moved:
    """A new item that gave mentions to one of yours, by the same name, is it.

    Its other notes follow, so that there are not two of the same.
    """
    items = await families(session, owner)
    moved: Moved = {}
    for new_id, targets in took.items():
        new = items.get(new_id)
        target = items.get(targets.most_common(1)[0][0])
        if new and target and name_key(new.name) == name_key(target.name):
            moved[new_id] = target.id
    for mention in await found_repository.all_mentions(session, owner):
        mention.entity_id = moved.get(mention.entity_id, mention.entity_id)
    await session.flush()
    return moved
