"""The events of a space's timeline."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes.service import NoteReferences, lock_note
from sonder.spaces import repository, timeline_repository
from sonder.spaces.schemas import SpaceNote, SpaceNotFoundError
from sonder.spaces.timeline_order import in_order, makes_circle
from sonder.spaces.timeline_schemas import (
    CircularOrderError,
    EventDetails,
    EventNotFoundError,
    EventPlacesOthersError,
    NoteNotInSpaceError,
    StoredEvent,
    TimelineEvent,
)


class Timeline:
    """The events of the owner's spaces. It is kept while switched off."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def events(self, owner: AccountId, space_id: UUID) -> list[TimelineEvent]:
        """Earliest first, each with its note's name as it is now."""
        async with self._database.transaction() as session:
            if await repository.space_by_id(session, owner, space_id) is None:
                raise SpaceNotFoundError(space_id)
            stored = await timeline_repository.events(session, owner, space_id)
        ids = [event.note_id for event in stored if event.note_id is not None]
        names = await self._notes.names(owner, ids)
        return [_listed(event, names) for event in in_order(stored)]

    async def save(
        self, owner: AccountId, space_id: UUID, event_id: UUID, details: EventDetails
    ) -> None:
        """Add an event, or replace it. Sending it again changes nothing."""
        async with self._database.transaction() as session:
            await _lock_timeline(session, owner, space_id)
            stored = await timeline_repository.events(session, owner, space_id)
            _require_order(stored, event_id, details)
            await _require_member(session, owner, space_id, details.note_id)
            created = {event.id: event.created_at for event in stored}
            event = StoredEvent(
                **dict(details),
                id=event_id,
                created_at=created.get(event_id, datetime.now(UTC)),
            )
            await timeline_repository.save_event(session, owner, space_id, event)

    async def remove(self, owner: AccountId, space_id: UUID, event_id: UUID) -> None:
        """Refused while others are placed by it. A missing one changes nothing."""
        async with self._database.transaction() as session:
            await _lock_timeline(session, owner, space_id)
            stored = await timeline_repository.events(session, owner, space_id)
            if any(
                event.placement and event.placement.anchor_id == event_id
                for event in stored
            ):
                raise EventPlacesOthersError(event_id)
            await timeline_repository.remove_event(session, owner, space_id, event_id)


async def _lock_timeline(
    session: AsyncSession, owner: AccountId, space_id: UUID
) -> None:
    """One change at a time, so two cannot close a circle between them."""
    if await repository.lock_space(session, owner, space_id) is None:
        raise SpaceNotFoundError(space_id)


def _require_order(
    stored: list[StoredEvent], event_id: UUID, details: EventDetails
) -> None:
    if details.placement is None:
        return
    anchor = details.placement.anchor_id
    if makes_circle(stored, event_id, anchor):
        raise CircularOrderError(event_id)
    if anchor not in {event.id for event in stored}:
        raise EventNotFoundError(anchor)


async def _require_member(
    session: AsyncSession, owner: AccountId, space_id: UUID, note_id: UUID | None
) -> None:
    if note_id is None:
        return
    # Locked, so the note cannot be deleted before the event is saved.
    await lock_note(session, owner, note_id)
    members = await repository.members(session, owner, space_id)
    if note_id not in {member.object_id for member in members}:
        raise NoteNotInSpaceError(note_id)


def _listed(event: StoredEvent, names: dict[UUID, str]) -> TimelineEvent:
    # A note deleted since the event was read has no name to give.
    note = None
    if event.note_id is not None and event.note_id in names:
        note = SpaceNote(id=event.note_id, name=names[event.note_id])
    return TimelineEvent(
        id=event.id,
        name=event.name,
        date=event.date,
        placement=event.placement,
        note=note,
    )
