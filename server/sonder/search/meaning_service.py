"""Search by words and by meaning together. See by-meaning.md."""

import asyncio
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AccountModels, GatewayError, QueryEmbedding
from sonder.database.service import Database
from sonder.notes.service import (
    NoteReferences,
    PrivacyLevel,
    TextMatch,
    TextQuery,
    asks_for_exact_words,
    paragraph_matches,
)
from sonder.search.nearest import nearest
from sonder.search.schemas import SearchQuery
from sonder.search.service import Search

# How close a paragraph must be, measured on the sample notes with bge-m3.
LEAST_SIMILARITY = 0.45
# The most notes that meaning adds after those with the words.
MOST_BY_MEANING = 10
# A search never waits longer than this for the model.
MODEL_SECONDS = 10.0


class MatchedBy(StrEnum):
    WORDS = "words"
    MEANING = "meaning"


class MeaningState(StrEnum):
    USED = "used"
    # The local model is off, missing or too slow: these are word matches only.
    UNAVAILABLE = "unavailable"
    # A "quoted phrase" or a -word asks for exact words.
    NOT_USED = "not_used"


class FoundMatch(TextMatch):
    matched_by: MatchedBy


class SearchResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    matches: tuple[FoundMatch, ...]
    meaning: MeaningState


class MeaningSearch:
    """Finds the owner's notes. Another account's notes are never returned."""

    def __init__(self, database: Database, models: AccountModels) -> None:
        self._database = database
        self._models = models
        self._words = Search(database)
        self._references = NoteReferences(database)

    async def search(self, owner: AccountId, query: SearchQuery) -> SearchResult:
        """Notes with the words first, then notes that only mean something close."""
        by_words = await self._words.by_words(owner, query)
        first = _labelled(by_words, MatchedBy.WORDS)
        if asks_for_exact_words(query.words):
            return SearchResult(matches=first, meaning=MeaningState.NOT_USED)
        wanted = await self._embed(owner, query.words)
        if wanted is None:
            return SearchResult(matches=first, meaning=MeaningState.UNAVAILABLE)
        room = min(MOST_BY_MEANING, query.limit - len(first))
        close = await self._close(owner, query, wanted) if room > 0 else ()
        listed = {match.note_id for match in first}
        added: list[TextMatch] = []
        for match in close:
            if len(added) < room and match.note_id not in listed:
                listed.add(match.note_id)
                added.append(match)
        return SearchResult(
            matches=first + _labelled(added, MatchedBy.MEANING),
            meaning=MeaningState.USED,
        )

    async def _embed(self, owner: AccountId, words: str) -> QueryEmbedding | None:
        gateway = await self._models.gateway(owner)
        try:
            async with asyncio.timeout(MODEL_SECONDS):
                return await gateway.embed_query(owner, words)
        except (GatewayError, TimeoutError):
            return None

    async def _close(
        self, owner: AccountId, query: SearchQuery, wanted: QueryEmbedding
    ) -> tuple[TextMatch, ...]:
        """One per paragraph that is close enough, closest first."""
        keys = await nearest(self._database, owner, wanted, LEAST_SIMILARITY)
        # Privacy is asked now: it can change after the numbers were kept.
        levels = await self._references.paragraph_privacy(owner, list(keys))
        allowed = [
            key
            for key in keys
            if levels.get(key, PrivacyLevel.NO_AI) is not PrivacyLevel.NO_AI
        ]
        found = await paragraph_matches(
            self._database,
            owner,
            allowed,
            TextQuery(
                words=query.words,
                type_id=query.type_id,
                edited_from=query.edited_from,
                edited_before=query.edited_before,
                limit=query.limit,
            ),
        )
        return tuple(found[key] for key in allowed if key in found)


def _labelled(
    matches: tuple[TextMatch, ...] | list[TextMatch], by: MatchedBy
) -> tuple[FoundMatch, ...]:
    return tuple(FoundMatch(**m.model_dump(), matched_by=by) for m in matches)
