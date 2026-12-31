"""Which notes of a space come first, and which links join them.

Plain code with no database, so that the rules are easy to test. See
space_graph.md.
"""

from collections import Counter
from collections.abc import Collection

from sonder.graph.near_walk import Edge, Key


def inside(notes: Collection[Key], edges: Collection[Edge]) -> list[Edge]:
    """The links with both ends among these notes. Nothing else is looked at."""
    return [edge for edge in edges if edge.from_id in notes and edge.to_id in notes]


def ranked(notes: Collection[Key], edges: Collection[Edge]) -> tuple[Key, ...]:
    """Best first: with your link, then only AI's, then none; most linked; ID.

    `edges` are the links between the space's notes, so a link that leaves the
    space changes nothing.
    """
    links = Counter(end for edge in edges for end in (edge.from_id, edge.to_id))
    yours = {end for edge in edges if edge.yours for end in (edge.from_id, edge.to_id)}

    def best_first(note: Key) -> tuple[bool, bool, int, Key]:
        return (note not in yours, not links[note], -links[note], note)

    return tuple(sorted(notes, key=best_first))
