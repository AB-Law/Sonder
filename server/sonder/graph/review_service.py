"""The public side of the review queue. See review.md."""

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import found_repository
from sonder.graph.families import families
from sonder.graph.found_schemas import FoundKind
from sonder.graph.questions import Questions
from sonder.graph.review_answers import EditedAnswers
from sonder.graph.review_cards import Cards
from sonder.graph.review_history import decided
from sonder.graph.review_schemas import (
    About,
    Card,
    CardSide,
    Decided,
    Mergeable,
    Outcome,
    Picked,
)

__all__ = [
    "About",
    "Card",
    "CardSide",
    "Decided",
    "EditedAnswers",
    "Mergeable",
    "Outcome",
    "Picked",
    "ReviewQueue",
]


class ReviewQueue:
    """What the review screen lists, each for one owner."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._questions = Questions(database)
        self._cards = Cards(database)

    async def waiting(self, owner: AccountId) -> tuple[Card, ...]:
        """Oldest question first."""
        return await self._cards.of(owner, await self._questions.open(owner))

    async def decided(self, owner: AccountId) -> tuple[Decided, ...]:
        return await decided(self._database, owner)

    async def mergeable(self, owner: AccountId) -> tuple[Mergeable, ...]:
        """By name. What is already part of another is listed under that one."""
        async with self._database.transaction() as session:
            items = await families(session, owner)
            mentions = await found_repository.all_mentions(session, owner)
        heads = {items.head(m.entity_id) for m in mentions}
        found: list[Mergeable] = []
        for head in sorted(heads, key=lambda x: (x.name.casefold(), x.id)):
            members = {x.id for x in items.members(head.id)}
            found.append(
                Mergeable(
                    entity_id=head.id,
                    kind=FoundKind(head.kind),
                    name=head.name,
                    world_id=head.world_id,
                    notes=len({m.note_id for m in mentions if m.entity_id in members}),
                )
            )
        return tuple(found)
