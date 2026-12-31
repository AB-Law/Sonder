"""Public: the data for the graph of one space. See space_graph.md.

The graph and spaces modules share a layer, so the caller says which notes are
in the space.
"""

from collections.abc import Collection
from dataclasses import dataclass
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import near_repository, space_rank
from sonder.graph.drawn_links import NearLink, read_links
from sonder.graph.filters import GraphFilter, links_by, wanted_notes
from sonder.graph.near_walk import MOST_NOTES, Edge, Key
from sonder.graph.schemas import Frozen
from sonder.notes.card_service import NoteCard, note_cards
from sonder.notes.match_service import notes_named

__all__ = [
    "GraphFilter",
    "SpaceGraph",
    "SpaceGraphNote",
    "SpaceGraphs",
    "SpaceMatch",
]


class SpaceGraphNote(NoteCard):
    id: UUID


class SpaceGraph(Frozen):
    # Best first. Never more than 500.
    notes: tuple[SpaceGraphNote, ...]
    # The accepted links between those notes.
    links: tuple[NearLink, ...]
    # How many notes the filters leave, drawn or not.
    total: int
    # Send it as `after` for the next ones. Null when there are no more.
    next: int | None


class SpaceMatch(Frozen):
    """A note found by name, and the page it is on."""

    note_id: UUID
    # Send it as `after` to get the page that draws it.
    after: int


@dataclass(frozen=True, slots=True)
class _Narrowed:
    """A space's notes and links, narrowed, before a page of them is chosen."""

    edges: list[Edge]
    ranked: tuple[Key, ...]


class SpaceGraphs:
    """Reads only the owner's notes and links. Another account's are not there."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def of_notes(
        self,
        owner: AccountId,
        members: Collection[UUID],
        after: int = 0,
        filters: GraphFilter | None = None,
    ) -> SpaceGraph:
        """`members` are the notes in the space. Nothing outside them is given."""
        narrowed = await self._narrowed(owner, members, filters or GraphFilter())
        shown = narrowed.ranked[after : after + MOST_NOTES]
        ids = [UUID(note) for note in shown]
        cards = await note_cards(self._database, owner, ids)
        link_ids = [
            UUID(edge.link_id) for edge in space_rank.inside(set(shown), narrowed.edges)
        ]
        end = after + MOST_NOTES
        total = len(narrowed.ranked)
        return SpaceGraph(
            notes=tuple(
                SpaceGraphNote(id=note_id, **cards[note_id].model_dump())
                for note_id in ids
                # A note can be deleted between the two reads.
                if note_id in cards
            ),
            links=await read_links(self._database, owner, link_ids),
            total=total,
            next=end if end < total else None,
        )

    async def find(
        self,
        owner: AccountId,
        members: Collection[UUID],
        name: str,
        filters: GraphFilter | None = None,
    ) -> SpaceMatch | None:
        """The best note with this in its name, among all that `filters` leave."""
        narrowed = await self._narrowed(owner, members, filters or GraphFilter())
        async with self._database.transaction() as session:
            named = await notes_named(session, owner, name)
        for place, note in enumerate(narrowed.ranked):
            if note in named:
                return SpaceMatch(note_id=UUID(note), after=place)
        return None

    async def _narrowed(
        self, owner: AccountId, members: Collection[UUID], filters: GraphFilter
    ) -> _Narrowed:
        async with self._database.transaction() as session:
            edges = await near_repository.accepted_edges(session, owner)
            wanted = await wanted_notes(session, owner, filters)
        notes = {str(note_id) for note_id in members}
        followed = links_by(space_rank.inside(notes, edges), filters)
        if filters.by is not None:
            notes = {end for edge in followed for end in (edge.from_id, edge.to_id)}
        if wanted is not None:
            notes &= wanted
        return _Narrowed(followed, space_rank.ranked(notes, followed))
