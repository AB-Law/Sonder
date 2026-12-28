"""Writes and reads `ai_call`. Every query is limited to one owner."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.schemas import AiCall, CallResult, Place, Usage
from sonder.ai_gateway.tables import AiCallRow


def add(session: AsyncSession, owner: AccountId, call: AiCallRow) -> None:
    call.owner_id = owner
    session.add(call)


async def all_of(session: AsyncSession, owner: AccountId) -> tuple[AiCall, ...]:
    """Oldest first."""
    rows = await session.scalars(
        select(AiCallRow)
        .where(AiCallRow.owner_id == owner)
        .order_by(AiCallRow.created_at, AiCallRow.id)
    )
    return tuple(_as_call(row) for row in rows)


def _as_call(row: AiCallRow) -> AiCall:
    return AiCall(
        task=row.task,
        model=row.model,
        place=Place(row.place),
        result=CallResult(row.result),
        usage=Usage(
            input_tokens=row.input_tokens,
            output_tokens=row.output_tokens,
            cost_microdollars=row.cost_microdollars,
        ),
        created_at=row.created_at,
    )
