"""The unfinished ideas: old Inbox thoughts and drafts left alone."""

from datetime import datetime, timedelta
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.assistant.home_schemas import UnfinishedIdea, UnfinishedKind
from sonder.database.service import Database
from sonder.notes.service import Inbox, NoteReferences
from sonder.spaces.membership_service import Memberships

UNSORTED_FOR = timedelta(days=3)
UNTOUCHED_FOR = timedelta(days=14)


class Unfinished:
    def __init__(self, database: Database) -> None:
        self._inbox = Inbox(database)
        self._notes = NoteReferences(database)
        self._spaces = Memberships(database)

    async def ideas(
        self, owner: AccountId, now: datetime
    ) -> tuple[UnfinishedIdea, ...]:
        """All of them, newest first."""
        waiting = await self._waiting(owner, now - UNSORTED_FOR)
        listed = {idea.note_id for idea in waiting}
        drafts = await self._drafts(owner, now - UNTOUCHED_FOR, listed)
        return tuple(
            sorted(
                [*waiting, *drafts],
                key=lambda idea: (idea.since, idea.note_id),
                reverse=True,
            )
        )

    async def _waiting(
        self, owner: AccountId, before: datetime
    ) -> list[UnfinishedIdea]:
        old = {
            thought.note_id: thought.captured_at
            for thought in await self._inbox.waiting(owner)
            if thought.captured_at <= before
        }
        names = await self._notes.names(owner, old)
        return [
            UnfinishedIdea(
                note_id=note_id,
                name=name,
                kind=UnfinishedKind.INBOX,
                space_name=None,
                since=old[note_id],
            )
            for note_id, name in names.items()
            if name
        ]

    async def _drafts(
        self, owner: AccountId, before: datetime, listed: set[UUID]
    ) -> list[UnfinishedIdea]:
        spaces = await self._spaces.drafts(owner)
        edited = await self._notes.edit_times(owner, spaces.keys() - listed)
        old = {note_id: at for note_id, at in edited.items() if at <= before}
        names = await self._notes.names(owner, old)
        return [
            UnfinishedIdea(
                note_id=note_id,
                name=name,
                kind=UnfinishedKind.DRAFT,
                space_name=spaces[note_id],
                since=old[note_id],
            )
            for note_id, name in names.items()
            # An empty note is not an idea yet.
            if name
        ]
