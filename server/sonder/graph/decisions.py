"""Your rejections: recording them, and asking whether something was rejected.

Every query is limited to one owner.
"""

from collections.abc import Sequence
from uuid import UUID, uuid4

from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.graph.found_rules import name_key
from sonder.graph.found_schemas import Decision, FoundKind
from sonder.graph.found_tables import DecisionRow
from sonder.graph.schemas import Origin
from sonder.graph.tables import LinkRow


async def reject_link(
    session: AsyncSession, owner: AccountId, one: UUID, other: UUID
) -> None:
    """Remove every AI link between the two notes, and remember not to remake it."""
    session.add(
        DecisionRow(id=uuid4(), owner_id=owner, note_id=one, other_note_id=other)
    )
    await session.execute(
        delete(LinkRow).where(
            LinkRow.owner_id == owner,
            LinkRow.origin == Origin.AI,
            or_(
                (LinkRow.from_id == one) & (LinkRow.to_id == other),
                (LinkRow.from_id == other) & (LinkRow.to_id == one),
            ),
        )
    )


def reject_item(
    session: AsyncSession,
    owner: AccountId,
    note_id: UUID,
    kind: FoundKind,
    name: str,
) -> None:
    session.add(
        DecisionRow(
            id=uuid4(),
            owner_id=owner,
            note_id=note_id,
            kind=kind.value,
            name=name_key(name),
        )
    )


async def rejected_links(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> frozenset[UUID]:
    """The notes this one must not be linked to by AI, whichever way round."""
    rows = await session.execute(
        select(DecisionRow.note_id, DecisionRow.other_note_id).where(
            DecisionRow.owner_id == owner,
            DecisionRow.other_note_id.is_not(None),
            or_(DecisionRow.note_id == note_id, DecisionRow.other_note_id == note_id),
        )
    )
    return frozenset(
        other if one == note_id else one for one, other in rows if other is not None
    )


async def rejected_items(
    session: AsyncSession, owner: AccountId, note_id: UUID
) -> frozenset[tuple[str, str]]:
    """The kind and name key of each item rejected in this note."""
    rows = await session.execute(
        select(DecisionRow.kind, DecisionRow.name).where(
            DecisionRow.owner_id == owner, DecisionRow.note_id == note_id
        )
    )
    return frozenset((kind, name) for kind, name in rows if kind and name)


async def all_of(session: AsyncSession, owner: AccountId) -> Sequence[DecisionRow]:
    rows = await session.scalars(
        select(DecisionRow)
        .where(DecisionRow.owner_id == owner)
        .order_by(DecisionRow.created_at, DecisionRow.id)
    )
    return rows.all()


async def forget(session: AsyncSession, owner: AccountId, note_id: UUID) -> None:
    await session.execute(
        delete(DecisionRow).where(
            DecisionRow.owner_id == owner,
            or_(DecisionRow.note_id == note_id, DecisionRow.other_note_id == note_id),
        )
    )


def to_decision(row: DecisionRow) -> Decision:
    return Decision(
        id=row.id,
        note_id=row.note_id,
        other_note_id=row.other_note_id,
        kind=None if row.kind is None else FoundKind(row.kind),
        name=row.name,
        created_at=row.created_at,
    )
