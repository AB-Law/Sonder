"""The turns of open conversations, held in memory and never saved.

The browser is sent only an ID, so it cannot change what an earlier answer was
made from. Each answer has its own ID and remembers the turns before it, so an
answer the person never saw (one they stopped) is not carried into the next one.
Restarting Sonder forgets them all.
"""

from collections import OrderedDict
from uuid import UUID, uuid4

from sonder.accounts.service import AccountId
from sonder.ai_gateway.question_service import MAX_EARLIER_TURNS, Turn
from sonder.assistant.answer_schemas import Frozen

# The oldest answers are forgotten beyond this.
MOST_HELD = 200


class Conversation(Frozen):
    world_id: UUID
    # Oldest first.
    turns: tuple[Turn, ...] = ()


class Conversations:
    def __init__(self, most: int = MOST_HELD) -> None:
        self._most = most
        self._held: OrderedDict[tuple[AccountId, UUID], Conversation] = OrderedDict()

    def find(self, owner: AccountId, turn_id: UUID) -> Conversation | None:
        return self._held.get((owner, turn_id))

    def add(self, owner: AccountId, before: Conversation, turn: Turn) -> UUID:
        turn_id = uuid4()
        turns = (*before.turns, turn)[-MAX_EARLIER_TURNS:]
        self._held[owner, turn_id] = before.model_copy(update={"turns": turns})
        while len(self._held) > self._most:
            self._held.popitem(last=False)
        return turn_id
