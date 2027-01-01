"""The monthly cap on cloud calls. A month is a calendar month in UTC.

A call's highest possible cost is written down before it is made, and replaced
by its real cost afterwards. One that never finishes keeps the high figure.
"""

import json
from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway import prices, setting_repository
from sonder.ai_gateway.providers import Prompt
from sonder.ai_gateway.schemas import CallResult, Place, Spending, Usage
from sonder.ai_gateway.tables import AiCallRow
from sonder.database.service import Database

# Names this module's database locks, so they cannot meet anyone else's.
_LOCK = 147


async def reserve(
    database: Database, owner: AccountId, model: str, price: prices.Price, sent: Prompt
) -> UUID | None:
    """Count the call before making it. None if it would pass the cap."""
    schema = json.dumps(sent.shape.model_json_schema())
    cost = prices.estimate(price, (sent.message(), schema, sent.task, sent.notice()))
    return await book(database, owner, sent.task, model, cost)


async def book(
    database: Database, owner: AccountId, task: str, model: str, cost: int
) -> UUID | None:
    """Write down a cloud call of at most this cost. None if it would not fit."""
    async with database.transaction() as session:
        # Held until the transaction ends, so two calls cannot both fit.
        await session.execute(select(func.pg_advisory_xact_lock(_LOCK, owner)))
        cap = await setting_repository.monthly_cap(session, owner)
        if await _spent(session, owner) + cost > cap:
            return None
        key = uuid4()
        session.add(
            AiCallRow(
                id=key,
                owner_id=owner,
                task=task,
                model=model,
                place=Place.CLOUD.value,
                result=CallResult.PENDING.value,
                input_tokens=0,
                output_tokens=0,
                cost_microdollars=cost,
            )
        )
    return key


async def settle(
    database: Database,
    owner: AccountId,
    key: UUID,
    result: CallResult,
    usage: Usage | None,
) -> None:
    """Without a usage, the reserved cost stays."""
    async with database.transaction() as session:
        row = await _reserved(session, owner, key)
        row.result = result.value
        if usage is not None:
            row.input_tokens = usage.input_tokens
            row.output_tokens = usage.output_tokens
            row.cost_microdollars = usage.cost_microdollars


async def release(database: Database, owner: AccountId, key: UUID) -> None:
    """The call never reached a model, so it cost nothing."""
    async with database.transaction() as session:
        await session.delete(await _reserved(session, owner, key))


async def status(database: Database, owner: AccountId, model: str) -> Spending:
    """Paused means that not even a short call to the model would fit."""
    price = prices.PRICES.get(model)
    async with database.transaction() as session:
        spent = await _spent(session, owner)
        cap = await setting_repository.monthly_cap(session, owner)
    return Spending(
        spent_microdollars=spent,
        cap_microdollars=cap,
        paused=price is not None and spent + prices.estimate(price, ()) > cap,
        resets_on=_next_month(_this_month()),
    )


def _this_month() -> date:
    return datetime.now(UTC).date().replace(day=1)


def _next_month(first: date) -> date:
    # 32 days after the first of a month is always in the next one.
    return (first + timedelta(days=32)).replace(day=1)


async def _spent(session: AsyncSession, owner: AccountId) -> int:
    first = _this_month()
    start = datetime(first.year, first.month, 1, tzinfo=UTC)
    total = await session.scalar(
        select(func.sum(AiCallRow.cost_microdollars)).where(
            AiCallRow.owner_id == owner,
            AiCallRow.place == Place.CLOUD.value,
            AiCallRow.created_at >= start,
        )
    )
    return int(total or 0)


async def _reserved(session: AsyncSession, owner: AccountId, key: UUID) -> AiCallRow:
    rows = await session.scalars(
        select(AiCallRow).where(AiCallRow.owner_id == owner, AiCallRow.id == key)
    )
    return rows.one()
