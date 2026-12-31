"""Compares a model's answers with what a good reader would find."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from evals.dataset import names, normal
from evals.schemas import (
    Answers,
    ExpectedItem,
    FoundItem,
    Link,
    Note,
    NoteAnswer,
    SampleSet,
)
from sonder.graph.service import LinkKind

# These say the same thing read from either end.
EITHER_WAY = frozenset({LinkKind.RELATES_TO, LinkKind.CONTRADICTS})


class UnknownNoteError(ValueError):
    """The answers name a note that is not in the sample set."""


@dataclass(frozen=True)
class Count:
    """How one sort of suggestion did."""

    found: int = 0
    missed: int = 0
    wrong: int = 0

    def __add__(self, other: "Count") -> "Count":
        return Count(
            self.found + other.found,
            self.missed + other.missed,
            self.wrong + other.wrong,
        )


@dataclass(frozen=True)
class Score:
    items: Count
    links: Count
    related: Count
    wrong_merges: int
    # Of the links found, how many also say the right thing.
    right_kind: int
    # False if some "wrong" links and related pairs may well be right.
    complete: bool = True
    # False if related notes were not looked for.
    related_scored: bool = True


@dataclass(frozen=True)
class _Matched:
    """One note's result, and which real thing each model label was given to."""

    items: Count
    links: Count
    right_kind: int
    labels: tuple[tuple[str, str], ...]


def score(samples: SampleSet, answers: Answers) -> Score:
    answered = _by_note(samples, answers)
    matched = [
        _match(samples, note, answered.get(note.id, NoteAnswer(note_id=note.id)))
        for note in samples.notes
    ]
    return Score(
        items=sum((one.items for one in matched), Count()),
        links=sum((one.links for one in matched), Count()),
        related=_related(samples.related, answers.related or ()),
        wrong_merges=_wrong_merges(label for one in matched for label in one.labels),
        right_kind=sum(one.right_kind for one in matched),
        complete=samples.complete,
        related_scored=answers.related is not None,
    )


def repeats_joined(samples: SampleSet, answers: Answers) -> tuple[int, int]:
    """Of what was found again in a later note, how much got a label it had before.

    A model that joins nothing makes no wrong merge, so this is the other half.
    """
    answered = _by_note(samples, answers)
    given: dict[str, set[str]] = {}
    joined = again = 0
    for note in samples.notes:
        answer = answered.get(note.id, NoteAnswer(note_id=note.id))
        for label, who in _match(samples, note, answer).labels:
            before = given.setdefault(who, set())
            again += bool(before)
            joined += label in before
            before.add(label)
    return joined, again


def _by_note(samples: SampleSet, answers: Answers) -> dict[str, NoteAnswer]:
    known = {note.id for note in samples.notes}
    named = {answer.note_id for answer in answers.notes}
    named.update(note_id for pair in answers.related or () for note_id in pair)
    if unknown := sorted(named - known):
        raise UnknownNoteError(f"no sample note called {', '.join(unknown)}")
    if len(answers.notes) != len({answer.note_id for answer in answers.notes}):
        raise UnknownNoteError("a note is answered twice")
    return {answer.note_id: answer for answer in answers.notes}


def _match(samples: SampleSet, note: Note, answer: NoteAnswer) -> _Matched:
    """Each expected item is found once; saying it again counts as wrong.

    What is only fine to mention, or of a sort the set does not mark, counts
    neither way. It can still be wrongly merged.
    """
    open_items = list(note.items)
    fine = list(samples.fine.get(note.id, ()))
    labels: list[tuple[str, str]] = []
    hits = wrong = 0
    for found in answer.items:
        if (item := _take(open_items, found)) is not None:
            hits += 1
        elif (item := _take(fine, found)) is None:
            wrong += found.type not in samples.unmarked
            continue
        labels.append((found.entity, item.who))
    items = Count(hits, len(open_items), wrong)
    links, right_kind = _links(note, answer.links)
    return _Matched(items, links, right_kind, tuple(labels))


def _take(items: list[ExpectedItem], found: FoundItem) -> ExpectedItem | None:
    """Removes and returns the first item that `found` names."""
    for item in items:
        if item.type == found.type and normal(found.name) in names(item):
            items.remove(item)
            return item
    return None


def _links(note: Note, suggested: Sequence[Link]) -> tuple[Count, int]:
    """A link is found when it joins the right two items, whatever its kind."""
    open_links = list(note.links)
    right_kind = 0
    for found in suggested:
        for link in open_links:
            if _same_ends(note, link, found):
                right_kind += found.kind == link.kind
                open_links.remove(link)
                break
    hits = len(note.links) - len(open_links)
    return Count(hits, len(open_links), len(suggested) - hits), right_kind


def _same_ends(note: Note, expected: Link, found: Link) -> bool:
    source, target = _who(note, found.source), _who(note, found.target)
    wanted = _who(note, expected.source), _who(note, expected.target)
    if expected.kind in EITHER_WAY:
        return (source, target) in (wanted, wanted[::-1])
    return (source, target) == wanted


def _who(note: Note, name: str) -> str | None:
    return next((item.who for item in note.items if normal(name) in names(item)), None)


def _related(
    expected: Sequence[tuple[str, str]], suggested: Sequence[tuple[str, str]]
) -> Count:
    wanted = {frozenset(pair) for pair in expected}
    given = {frozenset(pair) for pair in suggested}
    hits = len(wanted & given)
    return Count(hits, len(wanted) - hits, len(given) - hits)


def _wrong_merges(labels: Iterable[tuple[str, str]]) -> int:
    """How many different things were folded into another under one label."""
    merged: dict[str, set[str]] = {}
    for label, who in labels:
        merged.setdefault(label, set()).add(who)
    return sum(len(things) - 1 for things in merged.values())
