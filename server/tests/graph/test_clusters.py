"""GR-6: how notes are sorted into groups, with no database."""

import random
from itertools import combinations

from sonder.graph import clusters
from sonder.graph.cluster_grouping import UNLINKED, Notes, grouped, within_worlds
from sonder.graph.near_walk import Edge


def edges(*pairs: tuple[str, str]) -> list[Edge]:
    return [Edge(f"{a}-{b}", a, b, yours=True) for a, b in pairs]


def clique(names: str) -> list[tuple[str, str]]:
    return list(combinations(names, 2))


def real(*names: str) -> Notes:
    return Notes(dict.fromkeys(names, "main"), ())


def test_two_tight_groups_with_one_link_between_them_stay_apart() -> None:
    linked = edges(*clique("abcd"), *clique("wxyz"), ("d", "w"))

    assert clusters.communities(linked) == (tuple("abcd"), tuple("wxyz"))


def test_the_same_links_give_the_same_groups_in_any_order() -> None:
    made = random.Random(3)  # noqa: S311 -- the same made-up graph each run
    notes = [f"{number:03}" for number in range(200)]
    ends = (made.sample(notes, 2) for _ in range(600))
    linked = edges(*[(a, b) for a, b in ends])
    first = clusters.communities(linked)

    for _ in range(3):
        made.shuffle(linked)
        assert clusters.communities(linked) == first


def test_one_very_large_group_is_one_group() -> None:
    hub = [f"{number:04}" for number in range(2_000)]

    groups = grouped(real(*hub), edges(*[(hub[0], note) for note in hub[1:]]))

    assert [(group.id, len(group.notes)) for group in groups] == [(hub[0], 2_000)]


def test_notes_with_no_links_are_one_group_of_their_own() -> None:
    groups = grouped(real("a", "b", "c", "d"), edges(("c", "d")))

    assert [(group.id, set(group.notes)) for group in groups] == [
        ("c", {"c", "d"}),
        (UNLINKED, {"a", "b"}),
    ]


def test_a_group_is_named_after_its_most_linked_note() -> None:
    (group,) = grouped(real("a", "b", "c"), edges(("a", "c"), ("b", "c")))

    assert (group.id, group.named_after) == ("c", "c")


def test_worlds_are_never_in_one_group() -> None:
    notes = Notes({"a": "main", "b": "main", "k": "story", "q": "story"}, {"story"})
    linked = edges(("a", "b"), ("k", "a"), ("k", "b"), ("q", "a"))

    groups = grouped(notes, within_worlds(linked, notes))

    assert [(group.id, set(group.notes), group.world) for group in groups] == [
        ("a", {"a", "b"}, None),
        ("story", {"k", "q"}, "story"),
    ]


def test_a_filter_changes_what_shows_and_not_the_groups() -> None:
    linked = edges(("a", "c"), ("b", "c"))

    (group,) = grouped(real("a", "b", "c", "d"), linked, wanted={"a"})

    assert (group.id, group.notes) == ("c", ("a",))
