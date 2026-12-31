"""A typed question about paragraphs: what goes in and what comes back."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from sonder.ai_gateway.schemas import Frozen, GatewayError, Place, TaskName

MAX_QUESTION = 2_000
MAX_ANSWER = 20_000
MAX_EARLIER_TURNS = 10

# A note ID and the ID of one of its paragraphs.
Passage = tuple[UUID, UUID]


class PrivateTextError(GatewayError):
    """The cloud was asked for, but some of the text may not be sent there."""

    def __init__(self) -> None:
        super().__init__("Some of this text may not be sent to the cloud.")


class _Words(BaseModel):
    """Holds what someone typed, so a refusal must not quote it."""

    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)


class Turn(_Words):
    """A question already answered in this conversation."""

    question: str = Field(min_length=1, max_length=MAX_QUESTION, repr=False)
    answer: str = Field(max_length=MAX_ANSWER, repr=False)
    # `Answered.built_from` of that answer. The answer is as private as these.
    built_from: tuple[Passage, ...] = Field(min_length=1)


class QuestionRequest(_Words):
    """A question, the paragraphs to answer it from, and where to answer."""

    task: TaskName
    question: str = Field(min_length=1, max_length=MAX_QUESTION, repr=False)
    passages: tuple[Passage, ...] = Field(min_length=1)
    place: Place
    # Oldest first.
    earlier: tuple[Turn, ...] = Field(default=(), max_length=MAX_EARLIER_TURNS)


class Answered[Answer: BaseModel](Frozen):
    """The model's answer, and where it was made."""

    answer: Answer
    place: Place
    model: str
    # Every paragraph behind the answer, earlier turns' included, so dropping an
    # old turn does not make a later answer any less private.
    built_from: tuple[Passage, ...]
