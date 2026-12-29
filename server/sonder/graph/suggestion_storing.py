"""Keeps the unsure matches of one note that is being stored.

They add up: reading a note again does not ask about what it already holds, so
an open question stays for as long as the note mentions its name.
"""

from collections.abc import Sequence
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph import found_repository, reason_service
from sonder.graph.families import families
from sonder.graph.found_rules import name_key
from sonder.graph.found_schemas import NewSuggestion
from sonder.graph.suggestion_schemas import SuggestionState
from sonder.graph.suggestion_tables import SuggestionRow

Subject = tuple[str, str, UUID | None, UUID | None]


def _subject(kind: str, name: str, note: UUID | None, entity: UUID | None) -> Subject:
    return kind, name_key(name), note, entity


async def of_note(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> Sequence[SuggestionRow]:
    rows = await session.scalars(
        select(SuggestionRow)
        .where(SuggestionRow.owner_id == owner, SuggestionRow.note_id == note_id)
        .order_by(SuggestionRow.created_at, SuggestionRow.id)
    )
    return rows.all()


async def all_of(session: AsyncSession, owner: AccountId) -> Sequence[SuggestionRow]:
    rows = await session.scalars(
        select(SuggestionRow).where(SuggestionRow.owner_id == owner)
    )
    return rows.all()


async def refused_notes(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> frozenset[UUID]:
    """The notes you said a name in this one does not mean."""
    return frozenset(
        row.target_note_id
        for row in await of_note(session, owner, note_id)
        if row.state == SuggestionState.REJECTED and row.target_note_id
    )


async def confirmed_notes(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> frozenset[UUID]:
    """The notes you said a name in this one does mean."""
    return frozenset(
        row.target_note_id
        for row in await of_note(session, owner, note_id)
        if row.state == SuggestionState.APPROVED and row.target_note_id
    )


async def keep(
    session: AsyncSession,
    owner: AccountId,
    note_id: UUID,
    found: tuple[NewSuggestion, ...],
) -> None:
    """Call it after the note's mentions are stored."""
    mentioned = {
        (item.kind, name_key(item.name))
        for _, item in await found_repository.mentions_in(session, owner, note_id)
    }
    stored: dict[Subject, SuggestionRow] = {}
    for row in await of_note(session, owner, note_id):
        if row.state == SuggestionState.OPEN and (
            (row.kind, name_key(row.name)) not in mentioned
        ):
            await session.delete(row)
            continue
        key = _subject(row.kind, row.name, row.target_note_id, row.target_entity_id)
        stored[key] = row
    items = await families(session, owner)
    for new in found:
        key = _subject(new.kind, new.name, new.target_note_id, new.target_entity_id)
        if key[:2] not in mentioned:
            continue
        # An item dropped while the note was being stored has nothing to ask.
        if new.target_entity_id and items.get(new.target_entity_id) is None:
            continue
        if (row := stored.get(key)) is None:
            row = stored[key] = _row(owner, note_id, new)
            session.add(row)
        elif row.state == SuggestionState.OPEN:
            row.passage_id, row.quote = new.passage_id, new.quote
        else:
            continue
        reason_service.put(row, new.reason)


def _row(owner: AccountId, note_id: UUID, new: NewSuggestion) -> SuggestionRow:
    return SuggestionRow(
        id=uuid4(),
        owner_id=owner,
        note_id=note_id,
        passage_id=new.passage_id,
        kind=new.kind.value,
        name=" ".join(new.name.split()),
        quote=new.quote,
        target_note_id=new.target_note_id,
        target_entity_id=new.target_entity_id,
        state=SuggestionState.OPEN.value,
    )
