"""`python -m evals.waiting answers.json`: what if a new idea waited?

An experiment on saved answers; the app does not do this. An idea is shown only
once a second note mentions it. No model is asked. See trying.md.
"""

import argparse
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from evals.report import LEAST_RIGHT, right_share
from evals.schemas import Answers, FoundItem, ItemType, SampleSet
from evals.scoring import Score, repeats_joined, score
from evals.sets import NoteSet, load_set
from sonder.extraction.name_rules import words_of

NOTES_NEEDED = 2
# Showing next to nothing would pass the share right, so this must be met too.
LEAST_SHOWN = 0.75
LEAST_JOINED = 0.8


@dataclass(frozen=True)
class Waited:
    """The same answers, before and after ideas have to wait."""

    before: Score
    after: Score
    wrong_ideas: int
    wrong_ideas_hidden: int
    joined: int
    again: int

    @property
    def shown(self) -> float:
        """Of what a good reader would find, how much is shown."""
        items = self.after.items
        return items.found / max(items.found + items.missed, 1)


def named_alike_joined(answers: Answers) -> Answers:
    """Ideas with one name become one idea, whatever the model said of them."""

    def joined(item: FoundItem) -> FoundItem:
        if item.type is not ItemType.IDEA:
            return item
        return item.model_copy(update={"entity": " ".join(words_of(item.name))})

    return _each(answers, lambda items: tuple(joined(item) for item in items))


def without_waiting(answers: Answers) -> Answers:
    """Leaves out each idea that only one note mentions."""
    notes: dict[str, set[str]] = {}
    for note in answers.notes:
        for item in note.items:
            notes.setdefault(item.entity, set()).add(note.note_id)

    def shown(item: FoundItem) -> bool:
        return item.type is not ItemType.IDEA or len(notes[item.entity]) >= NOTES_NEEDED

    return _each(answers, lambda items: tuple(item for item in items if shown(item)))


def _each(
    answers: Answers,
    change: Callable[[tuple[FoundItem, ...]], tuple[FoundItem, ...]],
) -> Answers:
    notes = tuple(
        note.model_copy(update={"items": change(note.items)}) for note in answers.notes
    )
    return answers.model_copy(update={"notes": notes})


def waited(samples: SampleSet, answers: Answers) -> Waited:
    after = without_waiting(answers)
    before_ideas = _wrong_ideas(samples, answers)
    joined, again = repeats_joined(samples, answers)
    return Waited(
        before=score(samples, answers),
        after=score(samples, after),
        wrong_ideas=before_ideas,
        wrong_ideas_hidden=before_ideas - _wrong_ideas(samples, after),
        joined=joined,
        again=again,
    )


def _wrong_ideas(samples: SampleSet, answers: Answers) -> int:
    def only_ideas(items: tuple[FoundItem, ...]) -> tuple[FoundItem, ...]:
        return tuple(item for item in items if item.type is ItemType.IDEA)

    return score(samples, _each(answers, only_ideas)).items.wrong


def lines(result: Waited) -> str:
    before, after = right_share(result.before), right_share(result.after)
    joined = result.joined / max(result.again, 1)
    rows = (
        (after >= LEAST_RIGHT, f"At least 80% shown are right: {after:.1%}"),
        (result.shown >= LEAST_SHOWN, f"At least 75% listed shown: {result.shown:.1%}"),
        (
            result.after.wrong_merges == 0,
            f"No wrong merges: {result.after.wrong_merges}",
        ),
        (
            joined >= LEAST_JOINED,
            f"At least 80% of repeats joined: {joined:.0%} "
            f"({result.joined} of {result.again})",
        ),
    )
    return "\n".join(
        [
            f"Right before waiting: {before:.1%}",
            f"Wrong ideas hidden: {result.wrong_ideas_hidden} of {result.wrong_ideas}",
            *(f"{'PASS' if met else 'FAIL'}  {line}" for met, line in rows),
        ]
    )


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="evals.waiting", description=__doc__)
    parser.add_argument("answers", type=Path, nargs="+")
    parser.add_argument("--set", choices=list(NoteSet), default=NoteSet.YEAR)
    parser.add_argument("--kept-aside", action="store_true")
    parser.add_argument(
        "--join-names", action="store_true", help="ideas with one name are one idea"
    )
    options = parser.parse_args(arguments)
    samples = load_set(NoteSet(options.set), kept_aside=options.kept_aside)
    files: list[Path] = options.answers
    for file in files:
        answers = Answers.model_validate_json(file.read_text(encoding="utf-8"))
        if options.join_names:
            answers = named_alike_joined(answers)
        print(f"{file.name}\n{lines(waited(samples, answers))}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
