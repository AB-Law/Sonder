"""The experiments that need no database, on fixed answers."""

import json
from pathlib import Path

import pytest

from evals.known_names import KnownThings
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
from evals.shortlist import as_now, closest, listed, mixed, reached
from evals.waiting import main, named_alike_joined, waited, without_waiting
from sonder.extraction.answers import NoteReading, ReadItem

RUNNING = ExpectedItem(who="running", type=ItemType.IDEA, name="running")
SAMPLES = SampleSet(
    notes=tuple(
        Note(id=name, kind=NoteKind.JOURNAL, text="", items=(RUNNING,)) for name in "ab"
    ),
    related=(),
)


def idea(name: str, entity: str) -> FoundItem:
    return FoundItem(type=ItemType.IDEA, name=name, entity=entity)


def answers(first: tuple[FoundItem, ...], second: tuple[FoundItem, ...]) -> Answers:
    return Answers(
        notes=(
            NoteAnswer(note_id="a", items=first),
            NoteAnswer(note_id="b", items=second),
        )
    )


def test_an_idea_of_one_note_waits_and_a_person_does_not() -> None:
    ana = FoundItem(type=ItemType.PERSON, name="Ana", entity="3")
    found = answers(
        (idea("running", "1"), idea("a grey sky", "2"), ana), (idea("running", "1"),)
    )

    shown = without_waiting(found)

    assert [[i.name for i in n.items] for n in shown.notes] == [
        ["running", "Ana"],
        ["running"],
    ]


def test_ideas_with_one_name_can_be_joined_without_a_model() -> None:
    found = answers((idea("Running", "1"),), (idea("running", "2"),))

    assert waited(SAMPLES, found).shown == 0
    result = waited(SAMPLES, named_alike_joined(found))
    assert (result.shown, result.joined, result.again) == (1, 1, 1)


def test_the_command_reads_an_answers_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    file = tmp_path / "answers.json"
    file.write_text(Answers().model_dump_json(), encoding="utf-8")

    assert main([str(file), "--join-names"]) == 0

    assert "FAIL  At least 80% shown are right" in capsys.readouterr().out


def read(kind: ItemType, name: str) -> ReadItem:
    return ReadItem(type=kind, name=name, quote=f"{name} was here")


def listed_names(things: KnownThings) -> list[str]:
    description = things.shape().model_json_schema()["description"]
    assert description.startswith((NoteReading.__doc__ or "")[:40])
    return [row["name"] for row in json.loads(description.splitlines()[-1])]


def test_an_idea_is_listed_once_two_notes_mention_it() -> None:
    things = KnownThings()
    things.label("a", read(ItemType.IDEA, "running"), None)
    things.label("a", read(ItemType.PERSON, "Ana"), None)
    assert listed_names(things) == ["Ana"]

    things.label("b", read(ItemType.IDEA, "Running"), None)

    assert listed_names(things) == ["running", "Ana"]


def test_people_are_joined_only_by_a_number_that_fits() -> None:
    things = KnownThings()
    dev = read(ItemType.PERSON, "Dev")
    first = things.label("a", dev, None)

    assert things.label("b", dev, None) != first
    assert things.label("b", dev, 99) != first
    assert things.label("b", read(ItemType.PLACE, "Dev"), int(first)) != first
    assert things.label("b", read(ItemType.PERSON, "my son"), int(first)) == first


def test_a_pair_is_reached_from_either_side_and_by_other_mixes() -> None:
    near = (("a", 0.5), ("b", 0.5), ("c", 0.5), ("d", 0.5), ("e", 0.5), ("f", 0.9))
    ranked = {"x": near, "f": ()}

    assert reached([("f", "x")], ranked, as_now) == []
    assert reached([("f", "x")], ranked, closest) == [("f", "x")]
    assert mixed(near) == ["f", "a", "b", "c", "d"]


def test_the_pairs_kept_aside_have_an_end_that_was_not_tuned_on() -> None:
    tuned = {note.id for note in listed(kept_aside=False).notes}
    aside = listed(kept_aside=True)

    assert aside.related
    assert all(set(pair) - tuned for pair in aside.related)
