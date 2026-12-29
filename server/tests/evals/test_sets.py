"""The bigger sets can be scored, and count only what they mark."""

import pytest

from evals.__main__ import main
from evals.models import perfect
from evals.report import passed, right_share
from evals.schemas import (
    Answers,
    ExpectedItem,
    FoundItem,
    ItemType,
    Note,
    NoteAnswer,
    NoteKind,
    SampleSet,
)
from evals.scoring import Count, Score, score
from evals.sets import NoteSet, load_set

ANA = ExpectedItem(who="ana", type=ItemType.PERSON, name="Ana")
POOL = ExpectedItem(who="pool", type=ItemType.PLACE, name="pool")
SAMPLES = SampleSet(
    notes=(Note(id="a", kind=NoteKind.JOURNAL, text="", items=(ANA,)),),
    related=(),
    fine={"a": (POOL,)},
    unmarked=frozenset({ItemType.IDEA}),
    complete=False,
)


def scored(*found: tuple[ItemType, str, str]) -> Score:
    items = tuple(FoundItem(type=k, name=n, entity=e) for k, n, e in found)
    return score(SAMPLES, Answers(notes=(NoteAnswer(note_id="a", items=items),)))


def test_what_is_fine_or_unmarked_counts_neither_way() -> None:
    result = scored(
        (ItemType.PERSON, "Ana", "1"),
        (ItemType.PLACE, "pool", "2"),
        (ItemType.IDEA, "hope", "3"),
        (ItemType.PERSON, "Bo", "4"),
    )

    assert result.items == Count(found=1, wrong=1)
    assert right_share(result) == pytest.approx(0.5)


def test_something_only_fine_to_mention_can_still_be_wrongly_merged() -> None:
    result = scored((ItemType.PERSON, "Ana", "1"), (ItemType.PLACE, "pool", "1"))

    assert result.wrong_merges == 1


@pytest.mark.parametrize("chosen", list(NoteSet))
def test_a_perfect_model_passes_every_set(chosen: NoteSet) -> None:
    samples = load_set(chosen)

    assert passed(score(samples, perfect(samples)))


def test_the_notes_kept_aside_are_not_tuned_on() -> None:
    tuned = {note.id for note in load_set(NoteSet.YEAR).notes}
    aside = {note.id for note in load_set(NoteSet.YEAR, kept_aside=True).notes}

    assert aside
    assert not tuned & aside
    assert len(load_set(NoteSet.YEAR, whole=True).notes) == len(tuned | aside)


def test_the_command_takes_a_set() -> None:
    assert main(["--set", "year", "--kept-aside", "--model", "perfect"]) == 0
    with pytest.raises(SystemExit):
        main(["--kept-aside", "--model", "perfect"])
