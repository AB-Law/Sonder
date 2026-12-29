"""The bigger sets agree with themselves, so a score from them can be trusted."""

from pathlib import Path

import pytest

from evals.dataset import names, normal
from evals.year.loading import YEAR, BadNoteError, Year, load_year

LITBANK = YEAR.parent / "litbank"
SETS = {"year": load_year(), "litbank": load_year(LITBANK)}


@pytest.fixture(params=sorted(SETS))
def notes(request: pytest.FixtureRequest) -> Year:
    return SETS[str(request.param)]


def test_ids_are_their_own(notes: Year) -> None:
    assert len({one.note.id for one in notes.notes}) == len(notes.notes)


def test_every_marked_name_is_in_its_note(notes: Year) -> None:
    for one in notes.notes:
        for item in (*one.note.items, *one.fine):
            assert normal(item.name) in normal(one.note.text), one.note.id


def test_every_link_joins_two_items_that_must_be_found(notes: Year) -> None:
    for one in notes.notes:
        known = {name for item in one.note.items for name in names(item)}
        for link in one.note.links:
            assert {normal(link.source), normal(link.target)} <= known, one.note.id


def test_related_pairs_and_searches_name_real_notes(notes: Year) -> None:
    ids = {one.note.id for one in notes.notes}
    pairs = [frozenset(pair) for pair in notes.related]

    assert all(len(pair) == 2 and pair <= ids for pair in pairs)
    assert len(pairs) == len(set(pairs))
    assert all(case.finds in ids for case in notes.searches)


def test_the_year_is_big_and_a_third_is_kept_aside() -> None:
    notes = SETS["year"].notes

    assert len(notes) >= 300
    assert sum(one.kept_aside for one in notes) == len(notes) // 3


def test_the_two_devs_are_two_people() -> None:
    who = {item.who for one in SETS["year"].notes for item in one.note.items}

    assert {"dev-work", "dev-climb"} <= who


def test_a_link_to_something_unmarked_is_refused(tmp_path: Path) -> None:
    (tmp_path / "notes").mkdir()
    (tmp_path / "world.txt").write_text("a | idea | A |\n", encoding="utf-8")
    (tmp_path / "searches.txt").write_text("", encoding="utf-8")
    (tmp_path / "notes" / "1.md").write_text(
        "## n1 idea\n{A|a}\n> a causes b\n", encoding="utf-8"
    )

    with pytest.raises(BadNoteError):
        load_year(tmp_path)
