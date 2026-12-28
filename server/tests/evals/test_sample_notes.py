"""The sample notes agree with themselves, so a score can be trusted."""

from collections import Counter
from pathlib import Path

import pytest

from evals.__main__ import main
from evals.dataset import load, names, normal
from evals.models import perfect
from evals.scoring import score

SAMPLES = load()


def test_there_are_40_notes_of_four_kinds_with_their_own_ids() -> None:
    assert len(SAMPLES.notes) == 40
    assert len({note.id for note in SAMPLES.notes}) == 40
    assert all(count >= 6 for count in Counter(n.kind for n in SAMPLES.notes).values())


def test_every_expected_item_is_named_in_its_note() -> None:
    for note in SAMPLES.notes:
        for item in note.items:
            assert normal(item.name) in normal(note.text), (note.id, item.name)


def test_no_name_means_two_items_in_one_note() -> None:
    for note in SAMPLES.notes:
        known = [name for item in note.items for name in names(item)]
        assert len(known) == len(set(known)), note.id


def test_every_link_joins_two_items_of_its_note() -> None:
    for note in SAMPLES.notes:
        known = {name for item in note.items for name in names(item)}
        for link in note.links:
            assert {normal(link.source), normal(link.target)} <= known, note.id


def test_every_related_pair_is_two_different_notes() -> None:
    ids = {note.id for note in SAMPLES.notes}
    pairs = [frozenset(pair) for pair in SAMPLES.related]

    assert all(len(pair) == 2 and pair <= ids for pair in pairs)
    assert len(pairs) == len(set(pairs))


def test_some_notes_have_nothing_to_find() -> None:
    """EXTR-5: a model must not invent links for these."""
    assert sum(not note.items and not note.links for note in SAMPLES.notes) >= 3


def test_a_perfect_model_finds_everything() -> None:
    result = score(SAMPLES, perfect(SAMPLES))
    total = result.items + result.links + result.related

    assert (total.missed, total.wrong, result.wrong_merges) == (0, 0, 0)


@pytest.mark.parametrize(("model", "code"), [("perfect", 0), ("silent", 1)])
def test_the_command_passes_or_fails(model: str, code: int) -> None:
    assert main(["--model", model]) == code


def test_the_command_refuses_a_broken_answers_file(tmp_path: Path) -> None:
    broken = tmp_path / "answers.json"
    broken.write_text("{", encoding="utf-8")

    assert main(["--answers", str(broken)]) == 2
