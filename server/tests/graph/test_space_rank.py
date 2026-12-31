"""GR-4: the order of a space's notes, with no database."""

from sonder.graph.near_walk import Edge
from sonder.graph.space_rank import inside, ranked


def edge(from_id: str, to_id: str, *, yours: bool = True) -> Edge:
    return Edge(f"{from_id}-{to_id}", from_id, to_id, yours)


def test_a_link_that_leaves_the_space_is_not_looked_at() -> None:
    edges = [edge("a", "b"), edge("a", "out"), edge("out", "b")]

    assert inside({"a", "b"}, edges) == [edges[0]]


def test_yours_then_ai_only_then_no_links_each_most_linked_first() -> None:
    edges = [
        edge("y1", "y2"),
        edge("y2", "a1", yours=False),
        edge("a1", "a2", yours=False),
        edge("a1", "a3", yours=False),
    ]
    notes = {"none2", "none1", "a3", "a2", "a1", "y2", "y1"}

    order = ("y2", "y1", "a1", "a2", "a3", "none1", "none2")
    assert ranked(notes, edges) == order
