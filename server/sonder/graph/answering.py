"""Your answer to a question: yes, no, or take it back."""

from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import found_repository
from sonder.graph.families import families
from sonder.graph.found_rules import name_key
from sonder.graph.merging import merge_in
from sonder.graph.questions import Questions
from sonder.graph.schemas import LinkKind, Origin, ReviewState
from sonder.graph.suggestion_schemas import SuggestionNotFoundError, SuggestionState
from sonder.graph.suggestion_tables import SuggestionRow
from sonder.graph.tables import LinkRow


class Answers:
    """A yes to a note links to it. A yes to an item merges the two."""

    def __init__(self, database: Database) -> None:
        self._database = database
        self._questions = Questions(database)

    async def approve(self, owner: AccountId, suggestion_id: UUID) -> None:
        """Raises SuggestionNotFoundError, also for one that cannot be answered."""
        asked = {x.suggestion_id: x for x in await self._questions.open(owner)}
        if suggestion_id not in asked:
            raise SuggestionNotFoundError(suggestion_id)
        async with self._database.transaction() as session:
            row = await _in_state(session, owner, suggestion_id, SuggestionState.OPEN)
            if row.target_note_id:
                link_to(session, row, row.target_note_id)
            elif row.target_entity_id:
                source = await _source(session, row)
                row.merged_entity_id = await merge_in(
                    session, owner, row.target_entity_id, source
                )
            _decide(row, SuggestionState.APPROVED)

    async def reject(self, owner: AccountId, suggestion_id: UUID) -> None:
        """AI does not ask this again. Raises SuggestionNotFoundError."""
        async with self._database.transaction() as session:
            row = await _in_state(session, owner, suggestion_id, SuggestionState.OPEN)
            _decide(row, SuggestionState.REJECTED)

    async def take_back(self, owner: AccountId, suggestion_id: UUID) -> None:
        """Ask it again, undoing what a yes did. Raises SuggestionNotFoundError."""
        async with self._database.transaction() as session:
            row = await _existing(session, owner, suggestion_id)
            if row.state == SuggestionState.APPROVED:
                await _undo(session, owner, row)
            row.state = SuggestionState.OPEN.value
            row.decided_at = row.merged_entity_id = None


def _decide(row: SuggestionRow, state: SuggestionState) -> None:
    row.state = state.value
    row.decided_at = func.now()


def link_to(session: AsyncSession, row: SuggestionRow, target: UUID) -> None:
    """Marked as AI's, which found it, so that "Remove link" is offered."""
    session.add(
        LinkRow(
            # The question's own ID, so that taking the answer back finds it.
            id=row.id,
            owner_id=row.owner_id,
            from_id=row.note_id,
            to_id=target,
            passage_id=row.passage_id,
            kind=LinkKind.RELATES_TO.value,
            origin=Origin.AI.value,
            review_state=ReviewState.ACCEPTED.value,
        )
    )


async def _undo(session: AsyncSession, owner: AccountId, row: SuggestionRow) -> None:
    if row.merged_entity_id:
        merged = await found_repository.entity(session, owner, row.merged_entity_id)
        if merged is not None:
            merged.merged_into = merged.merged_at = None
    if row.target_note_id:
        await session.execute(
            delete(LinkRow).where(LinkRow.owner_id == owner, LinkRow.id == row.id)
        )


async def _source(session: AsyncSession, row: SuggestionRow) -> UUID:
    """The item this note's name stands for."""
    items = await families(session, row.owner_id)
    for _, item in await found_repository.mentions_in(
        session, row.owner_id, row.note_id
    ):
        if item.kind == row.kind and name_key(item.name) == name_key(row.name):
            return items.head(item.id).id
    raise SuggestionNotFoundError(row.id)


async def _existing(
    session: AsyncSession, owner: AccountId, suggestion_id: UUID
) -> SuggestionRow:
    row = await session.scalar(
        select(SuggestionRow).where(
            SuggestionRow.id == suggestion_id, SuggestionRow.owner_id == owner
        )
    )
    if row is None:
        raise SuggestionNotFoundError(suggestion_id)
    return row


async def _in_state(
    session: AsyncSession,
    owner: AccountId,
    suggestion_id: UUID,
    state: SuggestionState,
) -> SuggestionRow:
    row = await _existing(session, owner, suggestion_id)
    if row.state != state:
        raise SuggestionNotFoundError(suggestion_id)
    return row
