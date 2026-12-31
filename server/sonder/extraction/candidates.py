"""The notes and known items a found name could mean, all from one world."""

from dataclasses import dataclass
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.extraction.findings import FoundItem
from sonder.extraction.name_rules import NAME_WORDS, alike, same_name, words_of
from sonder.graph.service import KnownItem, KnownItems
from sonder.notes.service import (
    ListQuery,
    NoteList,
    NoteReferences,
    Notes,
    ParagraphKey,
    PrivacyLevel,
    strictest,
)

# A note's name line, and the next one, which usually says who or what it is.
NOTE_PASSAGES = 2
# How many mentions of an item are shown. One alone often says little of who it is.
ITEM_PASSAGES = 3


@dataclass(frozen=True)
class Candidate:
    """One thing a name could mean, and the paragraphs that show what it is."""

    same_name: bool
    # Empty when AI may not read it.
    passages: tuple[ParagraphKey, ...]
    note_id: UUID | None = None
    entity_id: UUID | None = None
    # How often an item has been mentioned.
    mentions: int = 0


@dataclass(frozen=True)
class Place:
    """The note being read and its world."""

    owner: AccountId
    note_id: UUID
    world_id: UUID


def _names(item: KnownItem) -> tuple[str, ...]:
    return (item.name, *item.also)


class Candidates:
    def __init__(self, database: Database) -> None:
        self._list = NoteList(database)
        self._notes = Notes(database)
        self._references = NoteReferences(database)
        self._items = KnownItems(database)

    async def known_items(self, place: Place) -> tuple[KnownItem, ...]:
        return await self._items.in_world(place.owner, place.world_id, place.note_id)

    async def items(
        self, place: Place, item: FoundItem, known: tuple[KnownItem, ...]
    ) -> list[Candidate]:
        return [
            Candidate(
                same_name=any(same_name(item.name, x) for x in _names(other)),
                passages=await self._mentions(place.owner, other.passages),
                entity_id=other.entity_id,
                mentions=len(other.passages),
            )
            for other in known
            if other.kind.value == item.type.value
            and any(alike(item.name, x) for x in _names(other))
        ]

    async def notes(self, place: Place, item: FoundItem) -> list[Candidate]:
        names: dict[UUID, str] = {}
        for word in words_of(item.name):
            query = ListQuery(name=word, world_id=place.world_id, limit=100)
            page = await self._list.page(place.owner, query)
            names.update({n.id: n.name for n in page.notes if alike(item.name, n.name)})
        names.pop(place.note_id, None)
        return [
            Candidate(
                same_name=same_name(item.name, name),
                passages=await self._opening(place.owner, note_id),
                note_id=note_id,
            )
            for note_id, name in names.items()
        ]

    async def _opening(
        self, owner: AccountId, note_id: UUID
    ) -> tuple[ParagraphKey, ...]:
        note = await self._notes.latest(owner, note_id)
        written = [p for p in note.paragraphs if p.text.strip()]
        keys = tuple((note_id, p.id) for p in written[:NOTE_PASSAGES])
        levels = await self._references.paragraph_privacy(owner, keys)
        readable = all(
            levels.get(key, PrivacyLevel.NO_AI) is not PrivacyLevel.NO_AI
            for key in keys
        )
        return keys if readable else ()

    async def _mentions(
        self, owner: AccountId, keys: tuple[ParagraphKey, ...]
    ) -> tuple[ParagraphKey, ...]:
        """The most private mentions AI may read, so that they decide where the
        whole comparison runs. The newest of them."""
        levels = await self._references.paragraph_privacy(owner, keys)
        readable = [
            key
            for key in keys
            if levels.get(key, PrivacyLevel.NO_AI) is not PrivacyLevel.NO_AI
        ]
        if not readable:
            return ()
        wanted = strictest(levels[key] for key in readable)
        shown = [key for key in readable if levels[key] is wanted][:ITEM_PASSAGES]
        found = [await self._with_what_follows(owner, key) for key in shown]
        return tuple(dict.fromkeys(key for keys in found for key in keys))

    async def _with_what_follows(
        self, owner: AccountId, key: ParagraphKey
    ) -> tuple[ParagraphKey, ...]:
        """A name on a line of its own does not say who it is. The next may."""
        texts = await self._references.paragraph_texts(owner, (key,))
        if len(texts.get(key, "").split()) > NAME_WORDS:
            return (key,)
        opening = await self._opening(owner, key[0])
        return opening if key in opening else (key,)
