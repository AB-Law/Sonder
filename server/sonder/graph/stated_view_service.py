"""The views you state about topics. See stated_views.md."""

from collections.abc import Sequence
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import stated_view_repository, stated_view_topics
from sonder.graph.found_rules import name_key
from sonder.graph.stated_view_repository import withdraw
from sonder.graph.stated_view_schemas import (
    NewView,
    StatedView,
    Topic,
    ViewNotFoundError,
    ViewState,
)
from sonder.graph.stated_view_tables import StatedViewRow
from sonder.notes.service import NoteReferences, lock_note

__all__ = [
    "NewView",
    "StatedView",
    "StatedViews",
    "Topic",
    "ViewNotFoundError",
    "name_key",
    "withdraw",
]


class StatedViews:
    """Every method takes the owner, and sees that owner's notes only."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def topics_in(self, owner: AccountId, note_id: UUID) -> tuple[Topic, ...]:
        """What AI found that this note mentions: items, and notes it linked."""
        async with self._database.transaction() as session:
            items = await stated_view_topics.item_topics(session, owner, note_id)
            linked = await stated_view_topics.linked_note_ids(session, owner, note_id)
        names = await self._notes.names(owner, linked)
        notes = [
            Topic(name=names[target], note_id=target)
            for target in linked
            if names.get(target)
        ]
        # A note first: its page is where the views are shown.
        return (*notes, *items)

    async def of_note(self, owner: AccountId, note_id: UUID) -> tuple[StatedView, ...]:
        """The views found in one note, without the rejected ones."""
        async with self._database.transaction() as session:
            rows = await stated_view_repository.of_note(session, owner, note_id)
        return tuple(
            StatedView(
                view_id=row.id,
                note_id=row.note_id,
                passage_id=row.passage_id,
                topic_name=row.topic_name,
                topic_note_id=row.topic_note_id,
                quote=row.quote,
            )
            for row in rows
            if row.state == ViewState.FOUND and row.quote is not None
        )

    async def store_in(
        self,
        session: AsyncSession,
        owner: AccountId,
        note_id: UUID,
        found: Sequence[NewView],
    ) -> None:
        """Replace what an earlier reading of the note found, in the caller's
        transaction. A view you rejected is not stored again.
        """
        if not await lock_note(session, owner, note_id):
            return
        before = await stated_view_repository.of_note(session, owner, note_id)
        rejected = [row for row in before if row.state == ViewState.REJECTED]
        # One found before keeps its ID, so a screen can still reject it.
        kept = {
            (row.passage_id, name_key(row.topic_name), row.quote): row
            for row in before
            if row.state == ViewState.FOUND
        }
        for new in found:
            if any(_same(row, new) for row in rejected):
                continue
            key = (new.passage_id, name_key(new.topic.name), new.quote)
            if row := kept.pop(key, None):
                row.topic_note_id = new.topic.note_id
            else:
                session.add(_row(owner, note_id, new))
        for row in kept.values():
            await session.delete(row)

    async def reject(self, owner: AccountId, view_id: UUID) -> None:
        """ "Not my view". Raises ViewNotFoundError."""
        async with self._database.transaction() as session:
            row = await self._row(session, owner, view_id)
            row.state = ViewState.REJECTED.value

    async def take_back(self, owner: AccountId, view_id: UUID) -> None:
        """Undo a rejection. Raises ViewNotFoundError."""
        async with self._database.transaction() as session:
            row = await self._row(session, owner, view_id)
            if row.quote is None:
                raise ViewNotFoundError(view_id)
            row.state = ViewState.FOUND.value

    async def _row(
        self, session: AsyncSession, owner: AccountId, view_id: UUID
    ) -> StatedViewRow:
        row = await session.get(StatedViewRow, view_id, with_for_update=True)
        if row is None or row.owner_id != owner:
            raise ViewNotFoundError(view_id)
        return row


def _same(rejected: StatedViewRow, new: NewView) -> bool:
    """The same topic, and the same paragraph or overlapping words.

    An edit changes the words, and a model quotes them a little differently each
    time, so the exact quote is not enough.
    """
    names = {name_key(name) for name in (new.topic.name, *new.topic.also)}
    if name_key(rejected.topic_name) not in names and (
        rejected.topic_note_id is None or rejected.topic_note_id != new.topic.note_id
    ):
        return False
    if rejected.passage_id == new.passage_id:
        return True
    if rejected.quote is None:
        return False
    old, words = name_key(rejected.quote), name_key(new.quote)
    return old in words or words in old


def _row(owner: AccountId, note_id: UUID, new: NewView) -> StatedViewRow:
    return StatedViewRow(
        id=uuid4(),
        owner_id=owner,
        note_id=note_id,
        passage_id=new.passage_id,
        topic_name=new.topic.name,
        topic_note_id=new.topic.note_id,
        quote=new.quote,
        state=ViewState.FOUND.value,
    )
