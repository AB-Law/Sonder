"""Which notes are within two links of one, best first, and a page of them.

Plain code with no database, so that the rules are easy to test. See near.md.
"""

from collections import Counter
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass

# A note's or link's ID as text. A walk hashes tens of thousands of them, and
# Python does that several times faster for text than for UUIDs.
Key = str
# The most notes one reply draws, the middle one included.
MOST_NOTES = 500


@dataclass(frozen=True, slots=True)
class Edge:
    """An accepted link, as far as the walk cares."""

    link_id: Key
    from_id: Key
    to_id: Key
    yours: bool


@dataclass(frozen=True, slots=True)
class Reached:
    note_id: Key
    steps: int
    # For two steps: the best note one step away that leads here.
    via: Key | None = None


@dataclass(frozen=True, slots=True)
class Page:
    # Best first. The middle note is always the first.
    notes: tuple[Reached, ...]
    # Where the next page starts, or None if this is the last.
    next: int | None


def walk(
    centre: Key, edges: Collection[Edge], worlds: Mapping[Key, Key]
) -> tuple[Reached, ...]:
    """Every note within two steps but the middle one, best first.

    `worlds` has each note that exists. A note in another world than the middle
    one is shown, but nothing is reached through it.
    """
    links = Counter(end for edge in edges for end in (edge.from_id, edge.to_id))
    near = _step(edges, {centre}, {centre}, worlds)
    first = _ranked(near, 1, links)
    home = worlds[centre]
    onward = {one.note_id for one in first if worlds[one.note_id] == home}
    seen = {centre, *near}
    far = _step(edges, onward, seen, worlds)
    place = {one.note_id: at for at, one in enumerate(first)}
    via = {
        note: min((start for start, _ in ways), key=place.__getitem__)
        for note, ways in far.items()
    }
    return (*first, *_ranked(far, 2, links, via))


def _step(
    edges: Iterable[Edge],
    starts: set[Key],
    seen: set[Key],
    worlds: Mapping[Key, Key],
) -> dict[Key, list[tuple[Key, bool]]]:
    """The new notes one link from `starts`, each with where from and whose."""
    found: dict[Key, list[tuple[Key, bool]]] = {}
    for edge in edges:
        for start, end in ((edge.from_id, edge.to_id), (edge.to_id, edge.from_id)):
            if start in starts and end not in seen and end in worlds:
                found.setdefault(end, []).append((start, edge.yours))
    return found


def _ranked(
    found: Mapping[Key, list[tuple[Key, bool]]],
    steps: int,
    links: Mapping[Key, int],
    via: Mapping[Key, Key] | None = None,
) -> list[Reached]:
    """Reached by your link before only by AI's, then the most linked, then ID."""

    def best_first(note: Key) -> tuple[bool, int, Key]:
        return (not any(yours for _, yours in found[note]), -links[note], note)

    return [
        Reached(note, steps, via[note] if via else None)
        for note in sorted(found, key=best_first)
    ]


def only(ranked: tuple[Reached, ...], wanted: Collection[Key]) -> tuple[Reached, ...]:
    """The wanted notes, in the same order.

    One whose way in is not wanted comes on its own, joined to nothing.
    """
    return tuple(
        Reached(one.note_id, one.steps, one.via if one.via in wanted else None)
        for one in ranked
        if one.note_id in wanted
    )


def page(centre: Key, ranked: tuple[Reached, ...], after: int) -> Page:
    """The notes from place `after` on that fit in one drawing.

    A note two steps away brings the note that leads to it, so that every dot
    is joined to the middle. That note may have been on an earlier page.
    """
    chosen = {centre: Reached(centre, 0)}
    by_id = {one.note_id: one for one in ranked}
    at = after
    while at < len(ranked):
        one = ranked[at]
        wanted = [by_id[one.via], one] if one.via else [one]
        new = [each for each in wanted if each.note_id not in chosen]
        if len(chosen) + len(new) > MOST_NOTES:
            break
        chosen.update((each.note_id, each) for each in new)
        at += 1
    place = {one.note_id: index for index, one in enumerate(ranked)}
    notes = sorted(chosen.values(), key=lambda one: place.get(one.note_id, -1))
    return Page(notes=tuple(notes), next=at if at < len(ranked) else None)


def drawn(
    notes: Collection[Key],
    edges: Iterable[Edge],
    worlds: Mapping[Key, Key],
    home: Key,
) -> tuple[Key, ...]:
    """The links between these notes. One end must be in the middle note's world."""
    return tuple(
        edge.link_id
        for edge in edges
        if edge.from_id in notes
        and edge.to_id in notes
        and home in (worlds[edge.from_id], worlds[edge.to_id])
    )
