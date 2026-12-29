"""Pairs of notes that what AI already found puts side by side.

No note is read again here: it uses the related notes and the found items.
"""

from collections.abc import Iterator
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph import found_repository
from sonder.graph.connection_schemas import Lead, Side
from sonder.graph.families import families


async def leads_of(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> tuple[Lead, ...]:
    """One for each other note. A related note goes before a shared name."""
    best: dict[UUID, Lead] = {}
    for lead in [
        *await _related(session, owner, note_id),
        *await _sharing(session, owner, note_id),
    ]:
        best.setdefault(lead.there.note_id, lead)
    return tuple(best.values())


async def _related(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> Iterator[Lead]:
    links = await found_repository.links_touching(session, owner, note_id)
    ends = (
        (
            (row.from_id, row.passage_id),
            (row.to_id, row.to_passage_id),
            row.from_id == note_id,
        )
        for row in links
        if row.reason is not None
    )
    return (
        _lead(start, end) if outward else _lead(end, start)
        for start, end, outward in ends
        if start[1] and end[1]
    )


async def _sharing(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> Iterator[Lead]:
    """Notes that mention a person, place or idea this one does."""
    mine = await found_repository.mentions_in(session, owner, note_id)
    if not mine:
        return iter(())
    items = await families(session, owner)
    here: dict[UUID, UUID] = {}
    for mention, entity in mine:
        here.setdefault(items.head(entity.id).id, mention.passage_id)
    theirs = await found_repository.all_mentions(session, owner)
    return (
        _lead((note_id, here[head]), (x.note_id, x.passage_id))
        for x in theirs
        if x.note_id != note_id and (head := items.head(x.entity_id).id) in here
    )


def _lead(here: tuple[UUID, UUID | None], there: tuple[UUID, UUID | None]) -> Lead:
    return Lead(
        here=Side.model_validate({"note_id": here[0], "passage_id": here[1]}),
        there=Side.model_validate({"note_id": there[0], "passage_id": there[1]}),
    )
