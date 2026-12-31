"""The order of a note's graph, and its pages."""

from uuid import uuid4

from sonder.graph.near_walk import (
    MOST_NOTES,
    Edge,
    Reached,
    drawn,
    only,
    page,
    walk,
)

HOME, STORY = "home", "story"


def note(number: int) -> str:
    return f"note {1000 + number}"


def edge(a: int, b: int, yours: bool = True) -> Edge:
    return Edge(str(uuid4()), note(a), note(b), yours)


def worlds(*numbers: int) -> dict[str, str]:
    return {note(number): HOME for number in numbers}


def order(reached: tuple[Reached, ...]) -> list[str]:
    return [one.note_id for one in reached]


def test_fewer_steps_then_yours_then_the_most_linked_then_id() -> None:
    edges = [
        edge(0, 1, yours=False),
        edge(2, 0),
        edge(0, 3),
        edge(3, 4),
        edge(0, 5),
    ]

    found = walk(note(0), edges, worlds(0, 1, 2, 3, 4, 5))

    assert order(found) == [note(3), note(2), note(5), note(1), note(4)]
    assert [one.steps for one in found] == [1, 1, 1, 1, 2]
    assert found[-1].via == note(3)


def test_nothing_is_reached_through_another_world_or_a_missing_note() -> None:
    edges = [edge(0, 1), edge(1, 2), edge(0, 3), edge(3, 4)]
    there = worlds(0, 2, 4) | {note(1): STORY}

    found = walk(note(0), edges, there)

    # 1 is shown but not walked from; 3 does not exist.
    assert order(found) == [note(1)]


def test_a_link_between_two_notes_of_another_world_is_not_drawn() -> None:
    edges = [edge(0, 1), edge(0, 2), edge(1, 2)]
    there = worlds(0) | {note(1): STORY, note(2): STORY}

    shown = drawn({note(0), note(1), note(2)}, edges, there, HOME)

    assert shown == (edges[0].link_id, edges[1].link_id)


def test_pages_hold_at_most_500_and_every_note_two_away_stays_joined() -> None:
    one_away = range(1, 701)
    two_away = range(701, 901)
    edges = [edge(0, n) for n in one_away]
    edges += [edge(1, n) for n in two_away]
    there = worlds(0, *one_away, *two_away)
    ranked = walk(note(0), edges, there)

    first = page(note(0), ranked, 0)
    assert first.next is not None
    second = page(note(0), ranked, first.next)

    assert len(first.notes) == MOST_NOTES
    assert second.next is None
    assert order(second.notes)[0] == note(0)
    # Note 1 leads to the others, so it comes again with them.
    assert note(1) in order(first.notes)
    assert note(1) in order(second.notes)
    everything = set(order(first.notes)) | set(order(second.notes))
    assert everything == set(there)


def test_a_match_beyond_the_first_500_is_on_the_first_page_once_filtered() -> None:
    edges = [edge(0, number) for number in range(1, 700)]
    ranked = walk(note(0), edges, worlds(*range(700)))

    kept = page(note(0), only(ranked, {note(650)}), 0)

    assert [one.note_id for one in kept.notes] == [note(0), note(650)]
    assert kept.next is None
