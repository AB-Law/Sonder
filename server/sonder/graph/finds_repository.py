"""Reads what a graph's finds need. Every query is limited to one owner."""

from collections.abc import Collection, Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.found_tables import DecisionRow, EntityRow, MentionRow
from sonder.graph.suggestion_schemas import SuggestionState
from sonder.graph.suggestion_tables import SuggestionRow


async def mentions_in(
    session: AsyncSession, owner: AccountId, note_ids: Collection[UUID]
) -> Sequence[tuple[MentionRow, EntityRow]]:
    """Each mention in these notes with its item, oldest first."""
    rows = await session.execute(
        select(MentionRow, EntityRow)
        .join(EntityRow, EntityRow.id == MentionRow.entity_id)
        .where(MentionRow.owner_id == owner, MentionRow.note_id.in_(note_ids))
        .order_by(MentionRow.created_at, MentionRow.id)
    )
    return [(mention, entity) for mention, entity in rows]


async def rejected_in(
    session: AsyncSession, owner: AccountId, note_ids: Collection[UUID]
) -> frozenset[tuple[UUID, str, str]]:
    """The note, kind and name key of each found item you rejected there."""
    rows = await session.execute(
        select(DecisionRow.note_id, DecisionRow.kind, DecisionRow.name).where(
            DecisionRow.owner_id == owner, DecisionRow.note_id.in_(note_ids)
        )
    )
    return frozenset((note, kind, name) for note, kind, name in rows if kind and name)


async def answered_with_a_note(
    session: AsyncSession, owner: AccountId
) -> Sequence[tuple[UUID, str, str]]:
    """Where you said yes, a name is that note: the note asked in, kind, name."""
    rows = await session.execute(
        select(SuggestionRow.note_id, SuggestionRow.kind, SuggestionRow.name).where(
            SuggestionRow.owner_id == owner,
            SuggestionRow.state == SuggestionState.APPROVED,
            SuggestionRow.target_note_id.is_not(None),
        )
    )
    return [(note, kind, name) for note, kind, name in rows]
