"""Which space a note's numbers are closest to (STOR-4)."""

from uuid import UUID

from evals.space_suggestion import load, passed
from sonder.extraction.space_fit import Numbers, likeliest, note_numbers

EAST = UUID(int=1)
NORTH = UUID(int=2)

SPACES: dict[UUID, list[Numbers]] = {
    EAST: [(1.0, 0.0, 0.0), (1.0, 0.0, 0.0)],
    NORTH: [(0.0, 1.0, 0.0), (0.0, 1.0, 0.0)],
}


def test_a_note_close_to_one_space_is_suggested_it() -> None:
    assert likeliest((1.0, 0.0, 0.0), SPACES) == EAST


def test_stor_4_close_to_nothing_is_not_sure() -> None:
    assert likeliest((0.0, 0.0, 1.0), SPACES) is None


def test_stor_4_as_close_to_two_spaces_is_not_sure() -> None:
    between = note_numbers([(1.0, 0.0, 0.0), (0.0, 1.0, 0.0)])
    assert between is not None

    assert likeliest(between, SPACES) is None


def test_a_space_with_one_note_is_not_enough_to_go_on() -> None:
    assert likeliest((1.0, 0.0), {EAST: [(1.0, 0.0)]}) is None


def test_a_note_without_numbers_has_none() -> None:
    assert note_numbers([]) is None
    assert note_numbers([(0.0, 0.0)]) is None


def test_the_score_fails_when_a_scene_with_no_story_is_given_one() -> None:
    scenes = load()
    right = [scene.story for scene in scenes.new_scenes]
    guessed = [story or "palace" for story in right]

    assert passed(scenes, right)
    assert not passed(scenes, guessed)
    assert not passed(scenes, [None] * len(right))
