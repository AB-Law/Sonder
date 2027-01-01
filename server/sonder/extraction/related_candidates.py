"""Picks which paragraphs of other notes are worth comparing with a note.

No model is asked here: it goes by the numbers already kept for each paragraph.
"""

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import Embeddings, least_similarity
from sonder.database.service import Database
from sonder.notes.service import (
    NoteReferences,
    ParagraphKey,
    PrivacyLevel,
    note_kinds,
)
from sonder.search.service import Near, nearby_paragraphs

# The most notes one note is compared with each time it is read.
MOST_COMPARED = 5
# Shorter paragraphs, such as headings and dates, give a model nothing to quote.
FEWEST_WORDS = 5
_LOOKED_AT = 40


@dataclass(frozen=True)
class Candidate:
    """A paragraph of this note and one of another's, close in meaning."""

    here: ParagraphKey
    there: ParagraphKey
    similarity: float


def long_enough(text: str) -> bool:
    return len(text.split()) >= FEWEST_WORDS


class Candidates:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def of_note(
        self,
        owner: AccountId,
        note_id: UUID,
        made: Sequence[Embeddings],
        known: Collection[UUID],
    ) -> tuple[Candidate, ...]:
        """The closest paragraph of each of the closest notes.

        Only notes in the same world, and none in `known`. Notes of another kind
        come first, then those of the same kind, each closest first.
        """
        near = await self._near(owner, note_id, made)
        near = [x for x in near if x.there[0] not in known]
        allowed = await self._allowed(owner, note_id, [x.there for x in near])
        best: dict[UUID, Candidate] = {}
        for candidate in sorted(near, key=lambda x: -x.similarity):
            if candidate.there in allowed:
                best.setdefault(candidate.there[0], candidate)
        kinds = await note_kinds(self._database, owner, {note_id, *best})
        own = kinds.get(note_id)
        # Sorting keeps the closest-first order within each of the two groups.
        ordered = sorted(best.values(), key=lambda x: kinds.get(x.there[0]) == own)
        return tuple(ordered[:MOST_COMPARED])

    async def _near(
        self, owner: AccountId, note_id: UUID, made: Sequence[Embeddings]
    ) -> list[Candidate]:
        found: list[Candidate] = []
        for model, here, numbers in [
            (one.model, key, values)
            for one in made
            for key, values in one.vectors.items()
        ]:
            near = Near(model, numbers, note_id, _LOOKED_AT)
            close = await nearby_paragraphs(self._database, owner, near)
            found += [
                Candidate(here, there, similarity)
                for there, similarity in close
                if similarity >= least_similarity(model)
            ]
        return found

    async def _allowed(
        self, owner: AccountId, note_id: UUID, keys: Sequence[ParagraphKey]
    ) -> frozenset[ParagraphKey]:
        others = {note for note, _ in keys}
        worlds = await self._notes.worlds(owner, {note_id, *others})
        # Privacy and words are asked now: both can change after the numbers.
        levels = await self._notes.paragraph_privacy(owner, set(keys))
        texts = await self._notes.paragraph_texts(owner, set(keys))
        return frozenset(
            key
            for key in keys
            if key[0] in worlds
            and worlds[key[0]] == worlds.get(note_id)
            and levels.get(key, PrivacyLevel.NO_AI) is not PrivacyLevel.NO_AI
            and long_enough(texts.get(key, ""))
        )
