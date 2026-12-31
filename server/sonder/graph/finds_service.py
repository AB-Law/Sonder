"""Public: the people, places and ideas with no note, for any graph. See finds.md."""

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import finds_repository
from sonder.graph.families import Families, families
from sonder.graph.found_rules import name_key
from sonder.graph.found_schemas import FoundKind
from sonder.graph.found_tables import EntityRow, MentionRow
from sonder.graph.near_walk import MOST_NOTES
from sonder.graph.schemas import Frozen
from sonder.notes.service import NoteReferences
from sonder.notes.world_names_service import names_in_world

__all__ = ["MOST_DOTS", "Find", "FindJoin", "Finds", "GraphFinds"]

# A find is a dot, and a view draws at most this many.
MOST_DOTS = MOST_NOTES


class FindJoin(Frozen):
    """A find and one note that mentions it, with the sentence."""

    note_id: UUID
    passage_id: UUID
    passage_text: str
    # The name this note has it by.
    as_name: str


class Find(Frozen):
    entity_id: UUID
    kind: FoundKind
    name: str
    # One for each drawn note that mentions it.
    joins: tuple[FindJoin, ...]


class Finds(Frozen):
    # The most mentioned first. Never more than there is room for.
    items: tuple[Find, ...]
    # How many there are, whether or not they fit.
    total: int


@dataclass(frozen=True, slots=True)
class _Read:
    mentions: Sequence[tuple[MentionRow, EntityRow]]
    items: Families
    rejected: frozenset[tuple[UUID, str, str]]
    # The kind and name key of each item that has a note.
    noted: frozenset[tuple[str, str]]
    note_names: frozenset[str]


class GraphFinds:
    """Reads only what is stored, and only the owner's. No AI is called."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def of_notes(
        self, owner: AccountId, note_ids: Sequence[UUID], other_dots: int = 0
    ) -> Finds:
        """What the drawn notes mention, in the world of the first of them.

        `note_ids` are the drawn notes, the middle one first if there is one,
        and `other_dots` counts whatever else is drawn.
        """
        worlds = await self._notes.worlds(owner, set(note_ids))
        if not note_ids or note_ids[0] not in worlds:
            return Finds(items=(), total=0)
        home = worlds[note_ids[0]]
        drawn = {note for note, world in worlds.items() if world == home}
        read = await self._read(owner, home, drawn)
        texts = await self._notes.paragraph_texts(
            owner, {(m.note_id, m.passage_id) for m, _ in read.mentions}
        )
        found = _finds(read, home, texts)
        room = max(0, MOST_DOTS - len(set(note_ids)) - other_dots)
        return Finds(items=found[:room], total=len(found))

    async def _read(self, owner: AccountId, home: UUID, notes: set[UUID]) -> _Read:
        async with self._database.transaction() as session:
            answered = await finds_repository.answered_with_a_note(session, owner)
        asked_in = await self._notes.worlds(owner, {note for note, _, _ in answered})
        async with self._database.transaction() as session:
            return _Read(
                mentions=await finds_repository.mentions_in(session, owner, notes),
                items=await families(session, owner),
                rejected=await finds_repository.rejected_in(session, owner, notes),
                noted=frozenset(
                    (kind, name_key(name))
                    for note, kind, name in answered
                    if asked_in.get(note) == home
                ),
                note_names=frozenset(
                    name_key(name)
                    for name in await names_in_world(session, owner, home)
                ),
            )


def _finds(
    read: _Read, home: UUID, texts: Mapping[tuple[UUID, UUID], str]
) -> tuple[Find, ...]:
    joins: dict[UUID, dict[UUID, FindJoin]] = {}
    for mention, entity in read.mentions:
        text = texts.get((mention.note_id, mention.passage_id), "")
        rejected = (mention.note_id, entity.kind, name_key(entity.name))
        # A quote no longer in the text was edited away.
        if (
            entity.world_id != home
            or mention.quote not in text
            or rejected in read.rejected
        ):
            continue
        head = read.items.head(entity.id).id
        joins.setdefault(head, {}).setdefault(
            mention.note_id,
            FindJoin(
                note_id=mention.note_id,
                passage_id=mention.passage_id,
                passage_text=text,
                as_name=entity.name,
            ),
        )
    found = [
        _find(read.items.head(head), tuple(by_note.values()))
        for head, by_note in joins.items()
        if not _has_note(read, head)
    ]
    return tuple(sorted(found, key=_most_mentioned))


def _most_mentioned(one: Find) -> tuple[int, str, str]:
    return (-len(one.joins), name_key(one.name), str(one.entity_id))


def _find(head: EntityRow, joins: Collection[FindJoin]) -> Find:
    return Find(
        entity_id=head.id,
        kind=FoundKind(head.kind),
        name=head.name,
        joins=tuple(joins),
    )


def _has_note(read: _Read, head: UUID) -> bool:
    """By any name it goes by, or because you said so."""
    return any(
        name_key(x.name) in read.note_names or (x.kind, name_key(x.name)) in read.noted
        for x in read.items.members(head)
    )
