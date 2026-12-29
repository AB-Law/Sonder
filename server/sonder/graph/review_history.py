"""What you decided, newest first: your answers, and what you merged by hand."""

from uuid import UUID

from sqlalchemy import select

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import found_repository
from sonder.graph.families import Families, families
from sonder.graph.review_schemas import Decided, Outcome
from sonder.graph.suggestion_schemas import SuggestionState
from sonder.graph.suggestion_tables import SuggestionRow
from sonder.notes.service import NoteReferences


async def decided(database: Database, owner: AccountId) -> tuple[Decided, ...]:
    async with database.transaction() as session:
        rows = (
            await session.scalars(
                select(SuggestionRow).where(
                    SuggestionRow.owner_id == owner,
                    SuggestionRow.state != SuggestionState.OPEN,
                )
            )
        ).all()
        items = await families(session, owner)
        entities = await found_repository.all_entities(session, owner)
    notes = {x.target_note_id for x in rows if x.target_note_id}
    names = await NoteReferences(database).names(owner, notes)
    found = [x for row in rows if (x := _answer(row, items, names))]
    answered = {row.merged_entity_id for row in rows}
    found += [
        Decided(
            id=row.id,
            outcome=Outcome.MERGED_BY_HAND,
            name=row.name,
            other_name=items.head(row.id).name,
            decided_at=row.merged_at,
        )
        for row in entities
        if row.merged_into and row.merged_at and row.id not in answered
    ]
    return tuple(sorted(found, key=lambda x: x.decided_at, reverse=True))


def _answer(
    row: SuggestionRow, items: Families, names: dict[UUID, str]
) -> Decided | None:
    """Empty if what it was about is gone, or the answer was since undone."""
    yes = row.state == SuggestionState.APPROVED
    if row.target_note_id:
        other = names.get(row.target_note_id)
        outcome = Outcome.LINKED if yes else Outcome.NOT_NOTE
    else:
        target = items.get(row.target_entity_id) if row.target_entity_id else None
        other = target.name if target else None
        outcome = Outcome.MERGED if yes else Outcome.NOT_SAME
        merged = items.get(row.merged_entity_id) if row.merged_entity_id else None
        # Split apart since, somewhere else.
        if merged and merged.merged_into is None:
            return None
    if other is None or row.decided_at is None:
        return None
    return Decided(
        id=row.id,
        outcome=outcome,
        name=row.name,
        other_name=other,
        decided_at=row.decided_at,
    )
