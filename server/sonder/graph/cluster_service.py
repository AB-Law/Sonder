"""Public: the data for the graph of everything, in groups. See clusters.md.

The graph and spaces modules share a layer, so the caller says which worlds are
separate spaces and what they are called.
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import near_repository, space_rank
from sonder.graph.cluster_grouping import (
    UNLINKED,
    Group,
    Notes,
    grouped,
    within_worlds,
)
from sonder.graph.cluster_schemas import (
    Cluster,
    ClusterKind,
    ClusterLink,
    ClusterMatch,
    ClusterNote,
    Clusters,
    GroupId,
    OpenCluster,
    OutwardLinks,
)
from sonder.graph.drawn_links import read_links
from sonder.graph.filters import GraphFilter, links_by, wanted_notes
from sonder.graph.near_walk import Edge, Key
from sonder.notes.card_service import blank_page_keys, note_cards, world_keys
from sonder.notes.match_service import notes_named
from sonder.notes.service import NoteReferences

__all__ = [
    "ClusterGraphs",
    "ClusterMatch",
    "ClusterNotFoundError",
    "Clusters",
    "GraphFilter",
    "GroupId",
    "OpenCluster",
]

# Together they are 500, the most a view draws: an open group sits among the
# closed ones.
MOST_GROUPS = 100
MOST_OPENED = 400


class ClusterNotFoundError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class _Grouping:
    edges: list[Edge]
    groups: tuple[Group, ...]
    # The names of the separate spaces, by world.
    spaces: Mapping[Key, str]


class ClusterGraphs:
    """Reads only the owner's notes and links. Another account's are not there."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def groups(
        self,
        owner: AccountId,
        separate: Mapping[UUID, str],
        after: int = 0,
        filters: GraphFilter | None = None,
    ) -> Clusters:
        """`separate` has each separate space's name, by its world's ID."""
        grouping = await self._grouping(owner, separate, filters or GraphFilter())
        page = grouping.groups[after : after + MOST_GROUPS]
        end = after + MOST_GROUPS
        total = len(grouping.groups)
        return Clusters(
            groups=await self._named(owner, grouping, page),
            links=_between(page, grouping.edges),
            total=total,
            notes_total=sum(len(group.notes) for group in grouping.groups),
            next=end if end < total else None,
        )

    async def opened(
        self,
        owner: AccountId,
        separate: Mapping[UUID, str],
        group_id: GroupId,
        after: int = 0,
        filters: GraphFilter | None = None,
    ) -> OpenCluster:
        """Raises ClusterNotFoundError if the filters leave no such group."""
        grouping = await self._grouping(owner, separate, filters or GraphFilter())
        group = next((g for g in grouping.groups if g.id == str(group_id)), None)
        if group is None:
            raise ClusterNotFoundError(group_id)
        shown = group.notes[after : after + MOST_OPENED]
        ids = [UUID(note) for note in shown]
        cards = await note_cards(self._database, owner, ids)
        link_ids = [
            UUID(edge.link_id) for edge in space_rank.inside(set(shown), grouping.edges)
        ]
        (named,) = await self._named(owner, grouping, [group])
        end = after + MOST_OPENED
        return OpenCluster(
            group=named,
            notes=tuple(
                ClusterNote(id=note_id, **cards[note_id].model_dump())
                for note_id in ids
                # A note can be deleted between the two reads.
                if note_id in cards
            ),
            links=await read_links(self._database, owner, link_ids),
            outward=_outward(set(shown), group, grouping),
            next=end if end < len(group.notes) else None,
        )

    async def find(
        self,
        owner: AccountId,
        separate: Mapping[UUID, str],
        name: str,
        filters: GraphFilter | None = None,
    ) -> ClusterMatch | None:
        """The first note with this in its name, going through the groups."""
        grouping = await self._grouping(owner, separate, filters or GraphFilter())
        async with self._database.transaction() as session:
            named = await notes_named(session, owner, name)
        for group_place, group in enumerate(grouping.groups):
            for place, note in enumerate(group.notes):
                if note in named:
                    return ClusterMatch(
                        note_id=UUID(note),
                        group_id=_public(group.id),
                        group_after=group_place,
                        after=place,
                    )
        return None

    async def _grouping(
        self,
        owner: AccountId,
        separate: Mapping[UUID, str],
        filters: GraphFilter,
    ) -> _Grouping:
        async with self._database.transaction() as session:
            edges = await near_repository.accepted_edges(session, owner)
            worlds = await world_keys(session, owner)
            blank = await blank_page_keys(session, owner)
            wanted = await wanted_notes(session, owner, filters)
        spaces = {str(world): name for world, name in separate.items()}
        # A day you only opened is not a note yet.
        blank -= {end for edge in edges for end in (edge.from_id, edge.to_id)}
        notes = Notes({k: v for k, v in worlds.items() if k not in blank}, spaces)
        followed = links_by(within_worlds(edges, notes), filters)
        groups = grouped(notes, followed, wanted, linked_only=filters.by is not None)
        return _Grouping(followed, groups, spaces)

    async def _named(
        self, owner: AccountId, grouping: _Grouping, groups: Sequence[Group]
    ) -> tuple[Cluster, ...]:
        tops = [UUID(g.named_after) for g in groups if g.named_after is not None]
        references = NoteReferences(self._database)
        names = await references.names(owner, tops)
        names |= await references.journal_titles(owner, tops)
        return tuple(_cluster(group, grouping.spaces, names) for group in groups)


def _public(group: Key) -> GroupId:
    return UNLINKED if group == UNLINKED else UUID(group)


def _cluster(
    group: Group, spaces: Mapping[Key, str], names: Mapping[UUID, str]
) -> Cluster:
    if group.world is not None:
        kind, name = ClusterKind.SEPARATE, spaces[group.world]
    elif group.named_after is not None:
        kind, name = ClusterKind.LINKED, names.get(UUID(group.named_after), "")
    else:
        kind, name = ClusterKind.UNLINKED, None
    return Cluster(id=_public(group.id), kind=kind, name=name, count=len(group.notes))


def _between(page: Sequence[Group], edges: list[Edge]) -> tuple[ClusterLink, ...]:
    group_of = {note: group.id for group in page for note in group.notes}
    counts: Counter[tuple[Key, Key]] = Counter()
    yours: set[tuple[Key, Key]] = set()
    for edge in edges:
        a, b = group_of.get(edge.from_id), group_of.get(edge.to_id)
        if a is not None and b is not None and a != b:
            pair = min(a, b), max(a, b)
            counts[pair] += 1
            if edge.yours:
                yours.add(pair)
    return tuple(
        ClusterLink(
            from_group_id=_public(a),
            to_group_id=_public(b),
            count=count,
            ai_only=(a, b) not in yours,
        )
        for (a, b), count in sorted(counts.items())
    )


def _outward(
    shown: set[Key], opened: Group, grouping: _Grouping
) -> tuple[OutwardLinks, ...]:
    other = {
        note: group.id
        for group in grouping.groups
        if group.id != opened.id
        for note in group.notes
    }
    counts: Counter[tuple[Key, Key]] = Counter()
    yours: set[tuple[Key, Key]] = set()
    for edge in grouping.edges:
        for note, end in ((edge.from_id, edge.to_id), (edge.to_id, edge.from_id)):
            if note in shown and end in other:
                counts[note, other[end]] += 1
                if edge.yours:
                    yours.add((note, other[end]))
    return tuple(
        OutwardLinks(
            note_id=UUID(note),
            group_id=_public(group),
            count=count,
            ai_only=(note, group) not in yours,
        )
        for (note, group), count in sorted(counts.items())
    )
