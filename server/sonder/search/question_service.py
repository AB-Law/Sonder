"""Finds the paragraphs that answer a question. See questions.md."""

from collections.abc import Sequence
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AccountModels, Place
from sonder.database.service import Database
from sonder.notes.question_reading_service import QuestionReading
from sonder.notes.service import (
    MAIN_WORLD_ID,
    NoteReferences,
    ParagraphKey,
    PrivacyLevel,
)
from sonder.search.context_limit import fitting
from sonder.search.main_words import main_words
from sonder.search.meaning_service import MeaningState
from sonder.search.nearest import nearest
from sonder.search.query_numbers import query_numbers

__all__ = ["FoundPassages", "MeaningState", "Passage", "Question", "QuestionPassages"]

# The most paragraphs taken by words, and the most by meaning.
_LOOKED_AT = 100
# Evens out the two rankings. The usual value for reciprocal rank fusion.
_RANK_WEIGHT = 60


class Question(BaseModel):
    """What was asked, and the one world to look in."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    # The database cannot take a null character.
    words: str = Field(min_length=1, max_length=1000, pattern=r"^[^\x00]*$")
    # Real life, unless one separate space is named by its ID.
    world_id: UUID = MAIN_WORLD_ID


class Passage(BaseModel):
    model_config = ConfigDict(frozen=True)

    note_id: UUID
    note_name: str
    paragraph_id: UUID
    text: str
    # Never "no AI". A "local only" one must not go to a cloud model.
    level: PrivacyLevel


class FoundPassages(BaseModel):
    model_config = ConfigDict(frozen=True)

    # Best first.
    passages: tuple[Passage, ...]
    # "unavailable" means these were found by words only.
    meaning: MeaningState


class QuestionPassages:
    """Finds the owner's paragraphs. Another account's are never returned."""

    def __init__(self, database: Database, models: AccountModels) -> None:
        self._database = database
        self._models = models
        self._reading = QuestionReading(database)
        self._references = NoteReferences(database)

    async def find(
        self, owner: AccountId, question: Question, *, stays_home: bool = False
    ) -> FoundPassages:
        """With `stays_home`, the question is sent to no company."""
        words = main_words(await self._reading.words_of(question.words))
        by_words = await self._reading.paragraphs_with(
            owner, question.world_id, words, _LOOKED_AT
        )
        models = self._models.choosing(Place.LOCAL) if stays_home else self._models
        by_meaning, meaning = await self._close(models, owner, question)
        keys = _merged(by_words, by_meaning)
        read = await self._reading.read(owner, keys)
        passages = (
            Passage(note_id=key[0], paragraph_id=key[1], **read[key].model_dump())
            for key in keys
            if key in read
        )
        return FoundPassages(passages=tuple(fitting(passages)), meaning=meaning)

    async def _close(
        self, models: AccountModels, owner: AccountId, question: Question
    ) -> tuple[tuple[ParagraphKey, ...], MeaningState]:
        """The paragraphs of this world close in meaning, closest first."""
        wanted = await query_numbers(models, owner, question.words)
        if not wanted:
            return (), MeaningState.UNAVAILABLE
        keys = await nearest(self._database, owner, wanted)
        worlds = await self._references.worlds(owner, {note for note, _ in keys})
        here = [key for key in keys if worlds.get(key[0]) == question.world_id]
        return tuple(here[:_LOOKED_AT]), MeaningState.USED


def _merged(*rankings: Sequence[ParagraphKey]) -> tuple[ParagraphKey, ...]:
    """One list from several: high in either, or found by both, comes first."""
    scores: dict[ParagraphKey, float] = {}
    for ranking in rankings:
        for place, key in enumerate(ranking):
            scores[key] = scores.get(key, 0.0) + 1 / (_RANK_WEIGHT + place)
    return tuple(sorted(scores, key=lambda key: -scores[key]))
