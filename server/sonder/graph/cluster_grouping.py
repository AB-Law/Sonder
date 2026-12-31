"""Sorts all your notes into the groups of the graph of everything.

Plain code with no database, so that the rules are easy to test. See
clusters.md.
"""

from collections import Counter
from collections.abc import Collection, Mapping
from dataclasses import dataclass

from sonder.graph import clusters, space_rank
from sonder.graph.near_walk import Edge, Key

# The ID of the group of notes with no links.
UNLINKED = "unlinked"


@dataclass(frozen=True, slots=True)
class Notes:
    """What is grouped. IDs are text, as the graph holds them."""

    # The world of every note.
    worlds: Mapping[Key, Key]
    # The worlds that are a separate space's. The rest is real life.
    separate: Collection[Key]


@dataclass(frozen=True, slots=True)
class Group:
    id: Key
    # The note it is named after, or None if it is not named after one.
    named_after: Key | None
    # A separate space's world, or None.
    world: Key | None
    # The notes to show, best first.
    notes: tuple[Key, ...]


def within_worlds(edges: Collection[Edge], notes: Notes) -> list[Edge]:
    """The links that do not leave a world. "Based on" pulls nothing together."""
    home = notes.worlds
    return [
        edge
        for edge in edges
        if edge.from_id in home
        and edge.to_id in home
        and home[edge.from_id] == home[edge.to_id]
    ]


def grouped(
    notes: Notes,
    edges: Collection[Edge],
    wanted: Collection[Key] | None = None,
    linked_only: bool = False,
) -> tuple[Group, ...]:
    """The largest first. `edges` must be within worlds: see `within_worlds`.

    `wanted` narrows what is shown, not how notes are grouped, so a group keeps
    its ID and name. `linked_only` leaves out notes that none of `edges` touch.
    """
    shown = _shown(notes, edges, wanted, linked_only)
    ranked = space_rank.ranked(notes.worlds, edges)
    group_of, named_after = _membership(notes, edges)
    members: dict[Key, list[Key]] = {}
    for note in ranked:
        if note in shown:
            members.setdefault(group_of[note], []).append(note)
    groups = [
        Group(
            key,
            named_after.get(key),
            key if key in notes.separate else None,
            tuple(inside),
        )
        for key, inside in members.items()
    ]
    return tuple(sorted(groups, key=lambda group: (-len(group.notes), group.id)))


def _shown(
    notes: Notes,
    edges: Collection[Edge],
    wanted: Collection[Key] | None,
    linked_only: bool,
) -> set[Key]:
    shown = set(notes.worlds)
    if linked_only:
        shown = {end for edge in edges for end in (edge.from_id, edge.to_id)}
    return shown if wanted is None else shown & set(wanted)


def _membership(
    notes: Notes, edges: Collection[Edge]
) -> tuple[dict[Key, Key], dict[Key, Key]]:
    """Each note's group, and the note that each linked group is named after."""
    group_of = {
        note: world if world in notes.separate else UNLINKED
        for note, world in notes.worlds.items()
    }
    links = Counter(end for edge in edges for end in (edge.from_id, edge.to_id))
    named_after: dict[Key, Key] = {}
    real = [edge for edge in edges if group_of[edge.from_id] == UNLINKED]
    for community in clusters.communities(real):
        top = min(community, key=lambda note: (-links[note], note))
        named_after[top] = top
        group_of.update(dict.fromkeys(community, top))
    return group_of, named_after
