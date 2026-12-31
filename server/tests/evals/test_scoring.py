"""The scorer, on fixed answers."""

import pytest

from evals.report import passed, report, right_share
from evals.schemas import (
    Answers,
    ExpectedItem,
    FoundItem,
    ItemType,
    Link,
    Note,
    NoteAnswer,
    NoteKind,
    SampleSet,
)
from evals.scoring import Count, Score, UnknownNoteError, repeats_joined, score
from sonder.graph.service import LinkKind

SAM = ExpectedItem(who="sam-brother", type=ItemType.PERSON, name="Sam")
OTHER_SAM = ExpectedItem(who="sam-accounts", type=ItemType.PERSON, name="Sam")
LEEDS = ExpectedItem(who="leeds", type=ItemType.PLACE, name="Leeds", also=("the city",))
CAUSES = Link(source="Sam", kind=LinkKind.CAUSES, target="Leeds")
SAMPLES = SampleSet(
    notes=(
        Note(
            id="a", kind=NoteKind.JOURNAL, text="", items=(SAM, LEEDS), links=(CAUSES,)
        ),
        Note(id="b", kind=NoteKind.JOURNAL, text="", items=(OTHER_SAM,)),
    ),
    related=(("a", "b"),),
)


def person(name: str, entity: str) -> FoundItem:
    return FoundItem(type=ItemType.PERSON, name=name, entity=entity)


def place(name: str) -> FoundItem:
    return FoundItem(type=ItemType.PLACE, name=name, entity=name)


def answer_a(*items: FoundItem, links: tuple[Link, ...] = ()) -> NoteAnswer:
    return NoteAnswer(note_id="a", items=items, links=links)


def scored(
    *notes: NoteAnswer, related: tuple[tuple[str, str], ...] | None = ()
) -> Score:
    return score(SAMPLES, Answers(notes=notes, related=related))


def test_everything_right_passes() -> None:
    result = scored(
        answer_a(person("Sam", "1"), place("Leeds"), links=(CAUSES,)),
        NoteAnswer(note_id="b", items=(person("Sam", "2"),)),
        related=(("b", "a"),),
    )

    assert result == Score(Count(found=3), Count(found=1), Count(found=1), 0, 1)
    assert passed(result)


def test_silence_misses_everything_and_fails() -> None:
    result = scored()

    assert result == Score(Count(missed=3), Count(missed=1), Count(missed=1), 0, 0)
    assert not passed(result)


def test_another_name_counts_and_capitals_and_the_do_not_matter() -> None:
    assert scored(answer_a(place("The  CITY"))).items == Count(found=1, missed=2)


def test_an_invented_or_repeated_item_is_wrong() -> None:
    result = scored(answer_a(person("Sam", "1"), person("Sam", "1"), place("Mars")))

    assert result.items == Count(found=1, missed=2, wrong=2)
    assert right_share(result) == pytest.approx(1 / 3)


def test_the_wrong_type_is_wrong() -> None:
    assert scored(answer_a(person("Leeds", "1"))).items == Count(missed=3, wrong=1)


def test_two_people_with_one_label_is_a_wrong_merge() -> None:
    result = scored(
        answer_a(person("Sam", "sam")),
        NoteAnswer(note_id="b", items=(person("Sam", "sam"),)),
    )

    assert result.wrong_merges == 1
    assert not passed(result)


@pytest.mark.parametrize(
    ("source", "kind", "target", "found", "right_kind"),
    [
        ("Sam", LinkKind.CAUSES, "Leeds", 1, 1),
        ("Sam", LinkKind.PART_OF, "the city", 1, 0),
        ("Leeds", LinkKind.CAUSES, "Sam", 0, 0),
        ("Sam", LinkKind.CAUSES, "Mars", 0, 0),
    ],
)
def test_a_link_needs_the_right_ends_the_right_way_round(
    source: str, kind: LinkKind, target: str, found: int, right_kind: int
) -> None:
    link = Link(source=source, kind=kind, target=target)

    result = scored(answer_a(links=(link,)))

    assert result.links == Count(found, 1 - found, 1 - found)
    assert result.right_kind == right_kind


def test_an_unmatched_pair_of_notes_is_wrong() -> None:
    result = scored(related=(("a", "a"),))

    assert result.related == Count(missed=1, wrong=1)


@pytest.mark.parametrize(
    "answers",
    [
        Answers(notes=(NoteAnswer(note_id="z"),)),
        Answers(related=(("a", "z"),)),
        Answers(notes=(NoteAnswer(note_id="a"), NoteAnswer(note_id="a"))),
    ],
)
def test_answers_about_unknown_or_repeated_notes_are_refused(answers: Answers) -> None:
    with pytest.raises(UnknownNoteError):
        score(SAMPLES, answers)


def test_links_inside_notes_have_no_target_but_related_notes_do() -> None:
    notes = (
        answer_a(person("Sam", "1"), place("Leeds")),
        NoteAnswer(note_id="b", items=(person("Sam", "2"),)),
    )

    assert passed(scored(*notes, related=(("a", "b"),)))
    not_looked_for = scored(*notes, related=None)
    assert not passed(not_looked_for)
    assert "related notes found: not scored" in report(not_looked_for)


def test_repeats_joined_counts_what_was_found_again_under_its_old_label() -> None:
    samples = SampleSet(
        notes=tuple(
            Note(id=name, kind=NoteKind.JOURNAL, text="", items=(SAM,))
            for name in ("a", "b", "c")
        ),
        related=(),
    )
    labels = {"a": "1", "b": "1", "c": "2"}
    answers = Answers(
        notes=tuple(
            NoteAnswer(note_id=note, items=(person("Sam", label),))
            for note, label in labels.items()
        )
    )

    assert repeats_joined(samples, answers) == (1, 2)


def test_the_report_names_each_target() -> None:
    lines = report(scored()).splitlines()

    assert sum(line.startswith("FAIL") for line in lines) == 2
    assert "PASS  No wrong merges: 0" in lines
