"""Picks the space a note's meaning is closest to, or none. No database, no AI.

See space_suggestion.md.
"""

from collections.abc import Collection, Mapping, Sequence
from math import sqrt
from uuid import UUID

Numbers = tuple[float, ...]

# A space with fewer readable notes than this shows too little to compare with.
FEWEST_NOTES = 2
# A space is judged by its closest notes, so a large one is not favoured.
CLOSEST = 3
# Guesses for bge-m3, not yet scored with the real model (`evals.space_suggestion`).
LEAST_CLOSE = 0.55
LEAST_LEAD = 0.05


def note_numbers(paragraphs: Collection[Numbers]) -> Numbers | None:
    """One list of numbers for a note: the average direction of its paragraphs."""
    units = [unit for numbers in paragraphs if (unit := _unit(numbers))]
    if not units:
        return None
    return _unit(tuple(sum(column) for column in zip(*units, strict=True)))


def likeliest(note: Numbers, spaces: Mapping[UUID, Sequence[Numbers]]) -> UUID | None:
    """None means "not sure": nothing is close, or two spaces are about as close."""
    ranked = sorted(
        (
            (_closeness(note, members), space_id)
            for space_id, members in spaces.items()
            if len(members) >= FEWEST_NOTES
        ),
        reverse=True,
    )
    if not ranked:
        return None
    best, space_id = ranked[0]
    second = ranked[1][0] if len(ranked) > 1 else 0.0
    sure = best >= LEAST_CLOSE and best - second >= LEAST_LEAD
    return space_id if sure else None


def _closeness(note: Numbers, members: Sequence[Numbers]) -> float:
    """The average cosine similarity to the closest notes. All are unit length."""
    alike = sorted(
        (sum(a * b for a, b in zip(note, other, strict=True)) for other in members),
        reverse=True,
    )[:CLOSEST]
    return sum(alike) / len(alike)


def _unit(numbers: Numbers) -> Numbers | None:
    length = sqrt(sum(value * value for value in numbers))
    return tuple(value / length for value in numbers) if length else None
