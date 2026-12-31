"""What a question to the assistant holds, and what comes back. See answers.md."""

from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from sonder.notes.service import MAIN_WORLD_ID

MAX_ASKED = 1_000


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class AnsweringPlace(StrEnum):
    """Where the question is answered. The gateway's `Place`, under a name of its
    own: the web client's type names must not clash.
    """

    LOCAL = "local"
    CLOUD = "cloud"


class Asked(Frozen):
    """A question. A refusal must not quote what was typed."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
        hide_input_in_errors=True,
    )

    # The database cannot take a null character.
    question: str = Field(
        min_length=1, max_length=MAX_ASKED, pattern=r"^[^\x00]*$", repr=False
    )
    # Shown to the person before sending, so it is never guessed.
    place: AnsweringPlace
    # Real life, unless one separate space is named by its ID.
    world_id: UUID = MAIN_WORLD_ID
    # The `turn_id` of the last answer shown. None starts a conversation.
    follows: UUID | None = None


class AnswerOutcome(StrEnum):
    ANSWERED = "answered"
    FOUND_NOTHING = "found_nothing"
    # It would need every note, which this version does not read.
    CANNOT_ANSWER_FULLY = "cannot_answer_fully"


class AnswerPoint(Frozen):
    """One thing the answer says, and your own words that show it."""

    # The AI's words.
    says: str
    # Your words, exactly as the paragraph has them.
    quote: str
    note_id: UUID
    paragraph_id: UUID
    note_name: str
    journal_day: date | None
    edited_at: datetime
    private: bool


class Reply(Frozen):
    outcome: AnswerOutcome
    points: tuple[AnswerPoint, ...] = ()
    # Where it was asked, and the model that answered. Empty if none was called.
    place: AnsweringPlace
    model: str = ""
    # Private paragraphs that were found and not sent to the cloud.
    left_out: int = 0
    # The local search model was off, so paragraphs were found by words only.
    words_only: bool = False
    # Send this as `follows` to ask a follow-up. None: keep the one you had.
    turn_id: UUID | None = None


class Reason(StrEnum):
    """Why there is no answer, for the screen to choose what to offer."""

    # The earlier turns cannot be used any more, or belong to another world.
    NEW_CONVERSATION = "new_conversation"
    # Earlier turns used private notes, so the cloud cannot continue them.
    PRIVATE_EARLIER = "private_earlier"
    NO_MODEL = "no_model"
    CAP_REACHED = "cap_reached"
    FAILED = "failed"


class Refusal(Frozen):
    detail: str
    reason: Reason


class AskRefusedError(Exception):
    """The message never holds the question or note text."""

    def __init__(self, reason: Reason, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason
