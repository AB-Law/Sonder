"""What can be scored. Real AI models join once the AI gateway can call them."""

from collections.abc import Callable
from enum import StrEnum

from evals.schemas import Answers, FoundItem, NoteAnswer, SampleSet

# A model reads the sample notes and suggests what it finds.
Model = Callable[[SampleSet], Answers]


class StandIn(StrEnum):
    """Pretend models with a known score, to check the report itself."""

    PERFECT = "perfect"
    SILENT = "silent"


def perfect(samples: SampleSet) -> Answers:
    return Answers(
        notes=tuple(
            NoteAnswer(
                note_id=note.id,
                items=tuple(
                    FoundItem(type=item.type, name=item.name, entity=item.who)
                    for item in note.items
                ),
                links=note.links,
            )
            for note in samples.notes
        ),
        related=samples.related,
    )


def silent(samples: SampleSet) -> Answers:
    return Answers()


MODELS: dict[StandIn, Model] = {StandIn.PERFECT: perfect, StandIn.SILENT: silent}
