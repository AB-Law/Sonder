"""The public side of suggesting a space for a note. It never moves a note.

No model is called: it compares the numbers already kept on this computer for
search by meaning. See space_suggestion.md.
"""

from collections.abc import Collection
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.extraction.space_fit import Numbers, likeliest, note_numbers
from sonder.extraction.suggestion_tables import DismissedSuggestionRow
from sonder.graph.service import linked_outside
from sonder.notes.service import NoteReferences, PrivacyLevel
from sonder.search.note_meanings_service import KeptMeaning, NoteMeanings
from sonder.spaces.service import Spaces

# The newest notes of each space that are compared, so a request stays quick.
NEWEST = 50


class SuggestedSpace(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: UUID
    name: str


class SpaceSuggestion(BaseModel):
    """No space means "not sure"."""

    model_config = ConfigDict(frozen=True)

    space: SuggestedSpace | None = None


class SpaceSuggestions:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._spaces = Spaces(database, linked_outside)
        self._references = NoteReferences(database)
        self._meanings = NoteMeanings(database)

    async def for_note(self, owner: AccountId, note_id: UUID) -> SpaceSuggestion:
        """Raises NoteNotFoundError. A note already in a space gets none."""
        if await self._spaces.of_note(owner, note_id):
            return SpaceSuggestion()
        # A journal page is not part of any story or research.
        if await self._references.journal_notes(owner, [note_id]):
            return SpaceSuggestion()
        kept = await self._readable(owner, [note_id])
        # Numbers from two models cannot be averaged or compared.
        model = kept[0].model if kept else ""
        note = note_numbers([m.numbers for m in kept if m.model == model])
        if note is None:
            return SpaceSuggestion()
        found = await self._closest(owner, note, model)
        # The next best is not offered instead: that would be a weaker guess.
        if found.space and found.space.id in await self._dismissed(owner, note_id):
            return SpaceSuggestion()
        return found

    async def dismiss(self, owner: AccountId, note_id: UUID, space_id: UUID) -> None:
        """Never suggest this space for this note again.

        Raises NoteNotFoundError or SpaceNotFoundError.
        """
        await self._spaces.of_note(owner, note_id)
        await self._spaces.get(owner, space_id)
        added = insert(DismissedSuggestionRow).values(
            note_id=note_id, space_id=space_id, owner_id=owner
        )
        async with self._database.transaction() as session:
            await session.execute(added.on_conflict_do_nothing())

    async def _dismissed(self, owner: AccountId, note_id: UUID) -> set[UUID]:
        row = DismissedSuggestionRow
        query = select(row.space_id).where(
            row.owner_id == owner, row.note_id == note_id
        )
        async with self._database.transaction() as session:
            return set(await session.scalars(query))

    async def _closest(
        self, owner: AccountId, note: Numbers, model: str
    ) -> SpaceSuggestion:
        spaces = {space.id: space for space in await self._spaces.all(owner)}
        members = {
            space_id: [
                n.id for n in (await self._spaces.notes(owner, space_id))[-NEWEST:]
            ]
            for space_id in spaces
        }
        every = {note_id for ids in members.values() for note_id in ids}
        numbers = await self._by_note(owner, every, model)
        found = likeliest(
            note,
            {
                space_id: [numbers[key] for key in ids if key in numbers]
                for space_id, ids in members.items()
            },
        )
        if found is None:
            return SpaceSuggestion()
        return SpaceSuggestion(space=SuggestedSpace(id=found, name=spaces[found].name))

    async def _by_note(
        self, owner: AccountId, note_ids: Collection[UUID], model: str
    ) -> dict[UUID, Numbers]:
        """Numbers from another model cannot be compared, so are left out."""
        paragraphs: dict[UUID, list[Numbers]] = {}
        for meaning in await self._readable(owner, note_ids):
            if meaning.model == model:
                paragraphs.setdefault(meaning.note_id, []).append(meaning.numbers)
        return {
            note_id: numbers
            for note_id, found in paragraphs.items()
            if (numbers := note_numbers(found))
        }

    async def _readable(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> list[KeptMeaning]:
        """The kept numbers may be behind the note, so both are checked now.

        Removed paragraphs and those now marked "no AI" are left out.
        """
        kept = await self._meanings.of_notes(owner, note_ids)
        keys = [(meaning.note_id, meaning.passage_id) for meaning in kept]
        present = await self._references.paragraph_texts(owner, keys)
        levels = await self._references.paragraph_privacy(owner, keys)
        return [
            meaning
            for meaning, key in zip(kept, keys, strict=True)
            if key in present
            and levels.get(key, PrivacyLevel.NO_AI) is not PrivacyLevel.NO_AI
        ]
