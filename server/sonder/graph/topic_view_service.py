"""The views on one topic, by date. See topic_views.md."""

from collections.abc import Sequence
from datetime import date
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import found_repository, stated_view_repository
from sonder.graph.families import Families
from sonder.graph.found_rules import name_key
from sonder.graph.found_tables import EntityRow
from sonder.graph.schemas import Frozen
from sonder.graph.stated_view_schemas import ViewState
from sonder.graph.stated_view_tables import StatedViewRow
from sonder.notes.first_saved_service import FirstSaved
from sonder.notes.quoted_service import NoteDates
from sonder.notes.service import MAIN_WORLD_ID, NoteReferences, PrivacyLevel

__all__ = ["DatedView", "TopicViews"]


class DatedView(Frozen):
    """What you said, when, and where it is written."""

    view_id: UUID
    note_id: UUID
    passage_id: UUID
    note_name: str
    # The journal page's day, or else the day the words were first saved.
    day: date
    journal: bool
    quote: str


class _Said(Frozen):
    """One stored view whose words may still be shown."""

    view_id: UUID
    note_id: UUID
    passage_id: UUID
    quote: str


class TopicViews:
    """Every method takes the owner, and sees that owner's notes only."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)
        self._dates = NoteDates(database)
        self._first_saved = FirstSaved(database)

    async def of_note(self, owner: AccountId, note_id: UUID) -> tuple[DatedView, ...]:
        """The views on the topic that this note is, oldest first."""
        worlds = await self._notes.worlds(owner, (note_id,))
        # A story's "Sam" is not your Sam.
        if worlds.get(note_id) != MAIN_WORLD_ID:
            return ()
        rows = await self._about(owner, note_id)
        return await self._dated(owner, await self._shown(owner, rows))

    async def _about(self, owner: AccountId, note_id: UUID) -> Sequence[StatedViewRow]:
        """The rows on this topic, without what you said is not your view."""
        names = await self._notes.names(owner, (note_id,))
        async with self._database.transaction() as session:
            rows = await stated_view_repository.all_of(session, owner)
            entities = await found_repository.all_entities(session, owner)
        keys = _topic_keys(names.get(note_id, ""), entities)
        linked = {row.topic_note_id for row in rows if row.topic_note_id}
        others = set(await self._notes.names(owner, linked)) - {note_id}
        about = [
            row
            for row in rows
            if row.topic_note_id == note_id
            # A view tied to another note is that note's, even by the same name.
            or (row.topic_note_id not in others and name_key(row.topic_name) in keys)
        ]
        # The same words can be stored under two names of one topic.
        rejected = {
            (row.note_id, row.quote)
            for row in about
            if row.state == ViewState.REJECTED.value
        }
        return [row for row in about if (row.note_id, row.quote) not in rejected]

    async def _shown(
        self, owner: AccountId, rows: Sequence[StatedViewRow]
    ) -> list[_Said]:
        """Those whose words are still there, outside a story, and not "no AI"."""
        said = {
            (row.note_id, row.quote): _Said(
                view_id=row.id,
                note_id=row.note_id,
                passage_id=row.passage_id,
                quote=row.quote,
            )
            for row in rows
            if row.quote is not None
        }
        keys = {(one.note_id, one.passage_id) for one in said.values()}
        worlds = await self._notes.worlds(owner, {note for note, _ in keys})
        levels = await self._notes.paragraph_privacy(owner, keys)
        texts = await self._notes.paragraph_texts(owner, keys)
        return [
            one
            for one in said.values()
            if worlds.get(one.note_id) == MAIN_WORLD_ID
            and levels.get((one.note_id, one.passage_id), PrivacyLevel.NO_AI)
            is not PrivacyLevel.NO_AI
            and one.quote in texts.get((one.note_id, one.passage_id), "")
        ]

    async def _dated(
        self, owner: AccountId, said: Sequence[_Said]
    ) -> tuple[DatedView, ...]:
        note_ids = {one.note_id for one in said}
        names = await self._notes.names(owner, note_ids)
        pages = await self._dates.of(owner, note_ids)
        days = {
            note_id: page.journal_day
            for note_id, page in pages.items()
            if page.journal_day
        }
        saved: dict[tuple[UUID, str], date] = {}
        for note_id in note_ids - days.keys():
            words = [one.quote for one in said if one.note_id == note_id]
            found = await self._first_saved.days(owner, note_id, words)
            saved.update({(note_id, quote): day for quote, day in found.items()})
        dated = [
            DatedView(
                **one.model_dump(),
                note_name=names.get(one.note_id, ""),
                day=day,
                journal=one.note_id in days,
            )
            for one in said
            # A note can be deleted between these reads.
            if (day := days.get(one.note_id) or saved.get((one.note_id, one.quote)))
        ]
        # Stable, so views of one day stay in the order they were found.
        return tuple(sorted(dated, key=lambda view: view.day))


def _topic_keys(name: str, entities: Sequence[EntityRow]) -> set[str]:
    """The note's name, and every name of a found item that goes by it."""
    key = name_key(name)
    if not key:
        return set()
    keys = {key}
    items = Families(entities)
    for entity in entities:
        family = {name_key(member.name) for member in items.members(entity.id)}
        # A story's items lend no names to yours.
        if entity.world_id == MAIN_WORLD_ID and key in family:
            keys |= family
    return keys
