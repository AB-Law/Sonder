"""Picks which paragraphs of other canon notes to hold against a note.

No model is asked here: it goes by the numbers already kept for each paragraph.
"""

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import Embeddings
from sonder.database.service import Database
from sonder.notes.service import NoteReferences, ParagraphKey, PrivacyLevel
from sonder.search.service import Near, nearby_paragraphs

# The most pairs one check asks a model about, so a long story stays affordable.
MOST_ASKED = 8
# Shorter paragraphs, such as headings and dates, state nothing to contradict.
FEWEST_WORDS = 4
# Enough to reach canon notes among all the others. See contradictions.md.
_LOOKED_AT = 500


@dataclass(frozen=True)
class Pair:
    """A paragraph of this note and one of another's."""

    here: ParagraphKey
    there: ParagraphKey
    similarity: float


def states_something(text: str) -> bool:
    return len(text.split()) >= FEWEST_WORDS


class CanonPairs:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def closest(
        self,
        owner: AccountId,
        note_id: UUID,
        made: Sequence[Embeddings],
        others: Collection[UUID],
    ) -> tuple[Pair, ...]:
        """The closest pairs with a paragraph of one of `others`, closest first."""
        found: list[Pair] = []
        for model, here, numbers in [
            (one.model, key, values)
            for one in made
            for key, values in one.vectors.items()
        ]:
            near = Near(model, numbers, note_id, _LOOKED_AT)
            close = await nearby_paragraphs(self._database, owner, near)
            found += [
                Pair(here, there, similarity)
                for there, similarity in close
                if there[0] in others
            ]
        usable = await self._usable(owner, {pair.there for pair in found})
        found.sort(key=lambda pair: -pair.similarity)
        return tuple([p for p in found if p.there in usable][:MOST_ASKED])

    async def _usable(
        self, owner: AccountId, keys: set[ParagraphKey]
    ) -> frozenset[ParagraphKey]:
        # Privacy and words are asked now: both can change after the numbers.
        levels = await self._notes.paragraph_privacy(owner, keys)
        texts = await self._notes.paragraph_texts(owner, keys)
        return frozenset(
            key
            for key in keys
            if levels.get(key, PrivacyLevel.NO_AI) is not PrivacyLevel.NO_AI
            and states_something(texts.get(key, ""))
        )
