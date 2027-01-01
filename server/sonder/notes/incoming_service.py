"""Stores a note that comes from a file, inside the caller's transaction.

Nothing you have written is written over. The one exception is a journal page
with no words on it yet, which the file fills.
"""

from dataclasses import dataclass, replace
from datetime import date, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes import (
    daily_repository,
    deletion_repository,
    privacy_repository,
    repository,
)
from sonder.notes.paragraphs import linked_notes, paragraphs_in
from sonder.notes.privacy_schemas import PrivacySetting
from sonder.notes.privacy_service import announce_privacy
from sonder.notes.references import as_name, first_words
from sonder.notes.schemas import Content, NewNote
from sonder.notes.tables import ObjectRow, ObjectVersionRow
from sonder.notes.versions import add_version, announce, new_row


@dataclass(frozen=True)
class IncomingNote:
    note_id: UUID
    content: Content
    created_at: datetime
    edited_at: datetime
    # The day, if this is a journal page.
    day: date | None
    setting: PrivacySetting


class Arrival(StrEnum):
    ADDED = "added"
    # The same words are here already, or you deleted this note.
    ALREADY_HERE = "already_here"
    # A note with this ID reads differently.
    CHANGED = "changed"
    # That day has a journal page with other words.
    DAY_HAS_PAGE = "day_has_page"


@dataclass(frozen=True)
class Received:
    arrival: Arrival
    note_id: UUID


async def receive_note(
    session: AsyncSession, owner: AccountId, incoming: IncomingNote
) -> Received:
    note_id = incoming.note_id
    if await deletion_repository.was_deleted(session, owner, note_id):
        return Received(Arrival.ALREADY_HERE, note_id)
    if await repository.lock_note(session, owner, note_id):
        same = await _reads_the_same(session, owner, note_id, incoming.content)
        return Received(Arrival.ALREADY_HERE if same else Arrival.CHANGED, note_id)
    if incoming.day is not None:
        await daily_repository.lock_day(session, owner, incoming.day)
        page = await daily_repository.note_of(session, owner, incoming.day)
        if page is not None:
            return await _into_page(session, owner, page, incoming)
    return await _create(session, owner, incoming)


async def destination(
    session: AsyncSession, owner: AccountId, incoming: IncomingNote
) -> UUID:
    """The note these words would end up in, before anything is stored."""
    if await repository.lock_note(session, owner, incoming.note_id):
        return incoming.note_id
    if incoming.day is None:
        return incoming.note_id
    page = await daily_repository.note_of(session, owner, incoming.day)
    return incoming.note_id if page is None else page


async def name_of(
    session: AsyncSession, owner: AccountId, note_id: UUID, content: Content
) -> str:
    """The note's name if it has words, or else the one `content` would give."""
    stored = await first_words(session, owner, [note_id])
    return stored.get(note_id) or next((as_name(line) for line in _lines(content)), "")


async def linked_from(
    database: Database, owner: AccountId, note_id: UUID
) -> dict[UUID, UUID]:
    """Each note the newest text links to, with the first paragraph that does."""
    async with database.transaction() as session:
        latest = await repository.latest_version(session, owner, note_id)
    found: dict[UUID, UUID] = {}
    for passage, targets in linked_notes(latest.content if latest else {}).items():
        for target in targets:
            if target is not None and target != note_id:
                found.setdefault(target, passage)
    return found


async def _words(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> tuple[ObjectVersionRow | None, list[str]]:
    latest = await repository.latest_version(session, owner, note_id)
    return latest, _lines(latest.content) if latest else []


def _lines(content: Content) -> list[str]:
    return [found.text for found in paragraphs_in(content) if found.text.strip()]


async def _reads_the_same(
    session: AsyncSession, owner: AccountId, note_id: UUID, content: Content
) -> bool:
    _, words = await _words(session, owner, note_id)
    return words == _lines(content)


async def _create(
    session: AsyncSession, owner: AccountId, incoming: IncomingNote
) -> Received:
    await repository.add_note_if_new(session, owner, incoming.note_id)
    if not await repository.lock_note(session, owner, incoming.note_id):
        # Another account has this ID, so the note gets one of its own.
        return await _create(session, owner, replace(incoming, note_id=uuid4()))
    await _write(session, owner, incoming, after=None)
    if incoming.setting is not PrivacySetting.DEFAULT:
        await privacy_repository.store(
            session, owner, incoming.note_id, incoming.setting
        )
    if incoming.day is not None:
        daily_repository.add(session, owner, incoming.day, incoming.note_id)
    await session.flush()
    return Received(Arrival.ADDED, incoming.note_id)


async def _into_page(
    session: AsyncSession, owner: AccountId, page: UUID, incoming: IncomingNote
) -> Received:
    """A page that was only opened has no words, so the file's words go on it."""
    await repository.lock_note(session, owner, page)
    latest, words = await _words(session, owner, page)
    if words == _lines(incoming.content):
        return Received(Arrival.ALREADY_HERE, page)
    if words:
        return Received(Arrival.DAY_HAS_PAGE, page)
    await _keep_local(session, owner, page)
    await _write(session, owner, replace(incoming, note_id=page), after=latest)
    return Received(Arrival.ADDED, page)


async def _keep_local(session: AsyncSession, owner: AccountId, page: UUID) -> None:
    """A choice made for the empty page must not send the file's words away."""
    chosen = (await privacy_repository.settings_of(session, owner, [page]))[page]
    if chosen is PrivacySetting.CLOUD_ALLOWED:
        await privacy_repository.store(session, owner, page, PrivacySetting.LOCAL_ONLY)
        await announce_privacy(session, owner, page)


async def _write(
    session: AsyncSession,
    owner: AccountId,
    incoming: IncomingNote,
    after: ObjectVersionRow | None,
) -> None:
    """Adds the version, with the dates of the file."""
    sent = NewNote(
        note_id=incoming.note_id, version_id=uuid4(), content=incoming.content
    )
    row = new_row(
        sent,
        number=after.number + 1 if after else 1,
        based_on_id=after.id if after else None,
    )
    row.created_at = incoming.edited_at
    await session.execute(
        update(ObjectRow)
        .where(ObjectRow.id == incoming.note_id, ObjectRow.owner_id == owner)
        .values(created_at=incoming.created_at)
    )
    await add_version(session, row)
    await repository.update_passages(
        session, owner, row, paragraphs_in(incoming.content)
    )
    await announce(session, owner, row)
