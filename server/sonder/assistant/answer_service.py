"""Public: answering a question with quotes from the notes. See answers.md.

It reads and never writes. The only thing stored is the gateway's record of the
model call, which holds no text.
"""

from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.ai_gateway.question_service import (
    Answered,
    PrivateTextError,
    QuestionRequest,
    Turn,
)
from sonder.ai_gateway.service import (
    AccountModels,
    CapReachedError,
    GatewayError,
    ModelTimeoutError,
    ModelUnavailableError,
    NoAiError,
    NoKeyError,
    Place,
    UnreadablePassageError,
)
from sonder.assistant.answer_points import Checked, checked
from sonder.assistant.answer_schemas import (
    MAX_ASKED,
    AnsweringPlace,
    AnswerOutcome,
    AnswerPoint,
    Asked,
    AskRefusedError,
    Reason,
    Reply,
)
from sonder.assistant.answer_shape import ModelAnswer
from sonder.assistant.broad_questions import needs_every_note
from sonder.assistant.conversations import Conversation, Conversations
from sonder.database.service import Database
from sonder.notes.quoted_service import NoteDates
from sonder.notes.service import NoteReferences, PrivacyLevel
from sonder.search.question_service import Passage, Question, QuestionPassages

TASK = "answer_question"
# Fewer than the gateway takes, so that they fit beside the paragraphs in what
# a local model can read. The newest one still counts the privacy of them all.
TURNS_SENT = 3
# The most of an earlier answer that is sent again.
_MOST_REMEMBERED = 2_000

_START_AGAIN = "This conversation cannot be continued. Start a new one."


class Assistant:
    """Holds the open conversations, so one is made for the whole app."""

    def __init__(self, database: Database, models: AccountModels) -> None:
        self._models = models
        self._passages = QuestionPassages(database, models)
        self._references = NoteReferences(database)
        self._dates = NoteDates(database)
        self._conversations = Conversations()

    async def ask(self, owner: AccountId, asked: Asked) -> Reply:
        """Raises AskRefusedError."""
        before = await self._before(owner, asked)
        if needs_every_note(asked.question):
            return Reply(outcome=AnswerOutcome.CANNOT_ANSWER_FULLY, place=asked.place)
        found = await self._passages.find(
            owner,
            _search(asked, before),
            stays_home=asked.place is AnsweringPlace.LOCAL,
        )
        sent = tuple(p for p in found.passages if _may_go(p, asked.place))
        reply = Reply(
            outcome=AnswerOutcome.FOUND_NOTHING,
            place=asked.place,
            left_out=len(found.passages) - len(sent),
            words_only=found.meaning == "unavailable",
        )
        if not sent:
            return reply
        answered = await self._answered(owner, asked, before, sent)
        reply = await self._replying(owner, reply, answered, sent)
        if not reply.points:
            return reply
        turn = Turn(
            question=asked.question,
            answer=_remembered(reply.points),
            built_from=answered.built_from,
        )
        turn_id = self._conversations.add(owner, before, turn)
        return reply.model_copy(update={"turn_id": turn_id})

    async def _before(self, owner: AccountId, asked: Asked) -> Conversation:
        """The conversation being followed up, all of it still in one world."""
        if asked.follows is None:
            return Conversation(world_id=asked.world_id)
        before = self._conversations.find(owner, asked.follows)
        if before is None or before.world_id != asked.world_id:
            raise AskRefusedError(Reason.NEW_CONVERSATION, _START_AGAIN)
        used = {note for turn in before.turns for note, _ in turn.built_from}
        # A note may have been moved to another world since it was quoted.
        worlds = await self._references.worlds(owner, used)
        if any(worlds.get(note) != asked.world_id for note in used):
            raise AskRefusedError(Reason.NEW_CONVERSATION, _START_AGAIN)
        return before

    async def _answered(
        self,
        owner: AccountId,
        asked: Asked,
        before: Conversation,
        sent: tuple[Passage, ...],
    ) -> Answered[ModelAnswer]:
        request = QuestionRequest(
            task=TASK,
            question=asked.question,
            passages=tuple((p.note_id, p.paragraph_id) for p in sent),
            place=Place(asked.place.value),
            earlier=before.turns[-TURNS_SENT:],
        )
        try:
            gateway = await self._models.choosing(Place(asked.place.value)).gateway(
                owner
            )
            return await gateway.ask_question(owner, request, ModelAnswer)
        except GatewayError as error:
            raise _refusal(error, following=bool(before.turns)) from None

    async def _replying(
        self,
        owner: AccountId,
        reply: Reply,
        answered: Answered[ModelAnswer],
        sent: tuple[Passage, ...],
    ) -> Reply:
        """The model's answer, with only what its quotes bear out."""
        reply = reply.model_copy(update={"model": answered.model})
        if answered.answer.needs_every_note:
            return reply.model_copy(
                update={"outcome": AnswerOutcome.CANNOT_ANSWER_FULLY}
            )
        points = await self._points(owner, checked(answered.answer, sent))
        if not points:
            return reply
        update = {"outcome": AnswerOutcome.ANSWERED, "points": points}
        return reply.model_copy(update=update)

    async def _points(
        self, owner: AccountId, kept: tuple[Checked, ...]
    ) -> tuple[AnswerPoint, ...]:
        notes: set[UUID] = {one.passage.note_id for one in kept}
        dates = await self._dates.of(owner, notes)
        # A note deleted while the model was answering is not quoted.
        return tuple(
            AnswerPoint(
                says=one.says,
                quote=one.quote,
                note_id=one.passage.note_id,
                paragraph_id=one.passage.paragraph_id,
                note_name=one.passage.note_name,
                private=one.passage.level is PrivacyLevel.LOCAL_ONLY,
                **dates[one.passage.note_id].model_dump(),
            )
            for one in kept
            if one.passage.note_id in dates
        )


def _may_go(passage: Passage, place: AnsweringPlace) -> bool:
    return place is AnsweringPlace.LOCAL or passage.level is PrivacyLevel.CLOUD_ALLOWED


def _search(asked: Asked, before: Conversation) -> Question:
    """A follow-up such as "has that changed?" needs the question before it."""
    words = asked.question
    if before.turns:
        words = f"{words} {before.turns[-1].question}"
    return Question(words=words[:MAX_ASKED], world_id=asked.world_id)


def _remembered(points: tuple[AnswerPoint, ...]) -> str:
    lines = "\n".join(f'{point.says} "{point.quote}"' for point in points)
    return lines[:_MOST_REMEMBERED]


def _refusal(error: GatewayError, *, following: bool) -> AskRefusedError:
    if following and isinstance(error, UnreadablePassageError | NoAiError):
        return AskRefusedError(Reason.NEW_CONVERSATION, _START_AGAIN)
    if following and isinstance(error, PrivateTextError):
        return AskRefusedError(
            Reason.PRIVATE_EARLIER,
            "Earlier answers used private notes, so the cloud cannot continue. "
            "Ask on this computer, or start a new conversation.",
        )
    if isinstance(error, CapReachedError):
        return AskRefusedError(Reason.CAP_REACHED, str(error))
    unreachable = isinstance(error, ModelUnavailableError | NoKeyError)
    if unreachable and not isinstance(error, ModelTimeoutError):
        return AskRefusedError(Reason.NO_MODEL, str(error))
    return AskRefusedError(Reason.FAILED, str(error))
