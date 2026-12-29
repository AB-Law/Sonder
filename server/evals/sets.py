"""The sets of notes that can be scored."""

from enum import StrEnum

from evals.dataset import load
from evals.schemas import ItemType, SampleSet
from evals.year.loading import YEAR, YearNote, load_year

LITBANK = YEAR.parent / "litbank"


class NoteSet(StrEnum):
    SAMPLE = "sample"
    YEAR = "year"
    LITBANK = "litbank"


# LitBank marks people and places only.
_UNMARKED = {NoteSet.LITBANK: frozenset({ItemType.IDEA})}
_FOLDERS = {NoteSet.YEAR: YEAR, NoteSet.LITBANK: LITBANK}


def load_set(
    chosen: NoteSet, *, kept_aside: bool = False, whole: bool = False
) -> SampleSet:
    """The notes to tune on, or those kept aside, or the `whole` set."""
    if chosen is NoteSet.SAMPLE:
        return load()
    year = load_year(_FOLDERS[chosen])
    notes: list[YearNote] = [
        one for one in year.notes if whole or one.kept_aside == kept_aside
    ]
    ids = {one.note.id for one in notes}
    return SampleSet(
        notes=tuple(one.note for one in notes),
        related=tuple(pair for pair in year.related if set(pair) <= ids),
        fine={one.note.id: one.fine for one in notes},
        unmarked=_UNMARKED.get(chosen, frozenset()),
        complete=False,
        searches=tuple(case for case in year.searches if case.finds in ids),
    )
