"""Loads the 40 sample notes, and reads names the same way everywhere."""

from pathlib import Path

from pydantic import TypeAdapter

from evals.schemas import ExpectedItem, Note, NoteKind, SampleSet, SearchCase

NOTES = Path(__file__).resolve().parent / "notes"


def normal(name: str) -> str:
    """A name without capitals, extra spaces or a leading "the"."""
    return " ".join(name.casefold().split()).removeprefix("the ")


def names(item: ExpectedItem) -> frozenset[str]:
    return frozenset(normal(name) for name in (item.name, *item.also))


def load(folder: Path = NOTES) -> SampleSet:
    notes = TypeAdapter(tuple[Note, ...])
    pairs = TypeAdapter(tuple[tuple[str, str], ...])
    searches = TypeAdapter(tuple[SearchCase, ...])
    return SampleSet(
        notes=tuple(
            note
            for kind in NoteKind
            for note in notes.validate_json(_read(folder / f"{kind}.json"))
        ),
        related=pairs.validate_json(_read(folder / "related.json")),
        searches=searches.validate_json(_read(folder / "searches.json")),
    )


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")
