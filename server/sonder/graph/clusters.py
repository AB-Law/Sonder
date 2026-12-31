"""Which notes link closely enough to be one group. See clusters.md.

The Louvain method, in plain Python with no library and no database. Whole
numbers only and a fixed order, so the same links always give the same groups.
"""

from collections import deque
from collections.abc import Collection, Sequence
from functools import lru_cache

from sonder.graph.near_walk import Edge, Key

# For each node, how many links it has to each other node.
_Links = list[dict[int, int]]


def communities(edges: Collection[Edge]) -> Sequence[Sequence[Key]]:
    """The linked notes, in groups. A note with no link is in none."""
    # In order, so that the order the links arrive in changes nothing.
    return _of_pairs(tuple(sorted((edge.from_id, edge.to_id) for edge in edges)))


# Opening a group asks for the same groups again. The key is every link's two
# note IDs, so changed links are never answered from here, and no text is held.
@lru_cache(maxsize=4)
def _of_pairs(pairs: tuple[tuple[Key, Key], ...]) -> tuple[tuple[Key, ...], ...]:
    notes = sorted({end for pair in pairs for end in pair})
    place = {note: index for index, note in enumerate(notes)}
    links: _Links = [{} for _ in notes]
    degrees = [0] * len(notes)
    for source, target in pairs:
        a, b = place[source], place[target]
        degrees[a] += 1
        degrees[b] += 1
        if a != b:
            links[a][b] = links[a].get(b, 0) + 1
            links[b][a] = links[b].get(a, 0) + 1
    groups = _joined(_merged(links, degrees), links)
    return tuple(tuple(notes[index] for index in group) for group in groups)


def _merged(links: _Links, degrees: list[int]) -> list[int]:
    """Each note's group: move, then treat each group as one node, until still."""
    labels = list(range(len(links)))
    while True:
        moved = _moved(links, degrees)
        numbers = {label: new for new, label in enumerate(dict.fromkeys(moved))}
        if len(numbers) == len(links):
            return labels
        moved = [numbers[label] for label in moved]
        labels = [moved[label] for label in labels]
        links, degrees = _shrunk(links, degrees, moved)


def _moved(links: _Links, degrees: list[int]) -> list[int]:
    """Moves each node to the neighbouring group that gains most, until none does.

    Only the neighbours of a node that moved are looked at again.
    """
    labels = list(range(len(links)))
    totals = list(degrees)
    all_ends = sum(degrees)
    waiting = deque(labels)
    queued = [True] * len(links)
    while waiting:
        node = waiting.popleft()
        queued[node] = False
        home, degree = labels[node], degrees[node]
        totals[home] -= degree
        best = _best(links[node], labels, totals, (home, degree, all_ends))
        totals[best] += degree
        if best == home:
            continue
        labels[node] = best
        for other in links[node]:
            if not queued[other] and labels[other] != best:
                queued[other] = True
                waiting.append(other)
    return labels


def _best(
    near: dict[int, int],
    labels: list[int],
    totals: list[int],
    node: tuple[int, int, int],
) -> int:
    """Stays unless another group is strictly better, so the moving ends.

    Of two equally better groups the lower number wins.
    """
    home, degree, all_ends = node
    shared: dict[int, int] = {}
    for other, count in near.items():
        label = labels[other]
        shared[label] = shared.get(label, 0) + count
    best = home
    best_score = shared.get(home, 0) * all_ends - degree * totals[home]
    for label, count in shared.items():
        score = count * all_ends - degree * totals[label]
        if score > best_score or (score == best_score and home != best > label):
            best, best_score = label, score
    return best


def _shrunk(
    links: _Links, degrees: list[int], labels: list[int]
) -> tuple[_Links, list[int]]:
    """One node for each group, with the links between the groups."""
    size = max(labels) + 1
    smaller: _Links = [{} for _ in range(size)]
    totals = [0] * size
    for node, near in enumerate(links):
        home = labels[node]
        totals[home] += degrees[node]
        for other, count in near.items():
            there = labels[other]
            if there != home:
                smaller[home][there] = smaller[home].get(there, 0) + count
    return smaller, totals


def _joined(labels: list[int], links: _Links) -> list[list[int]]:
    """Splits any group whose notes do not all reach each other inside it."""
    seen = [False] * len(labels)
    groups: list[list[int]] = []
    for start in range(len(labels)):
        if seen[start]:
            continue
        seen[start] = True
        group = [start]
        for node in group:  # grows as it is read
            for other in links[node]:
                if not seen[other] and labels[other] == labels[start]:
                    seen[other] = True
                    group.append(other)
        groups.append(group)
    return groups
