"""How much room one account's writing takes, for the hosted storage limit."""

from sqlalchemy import BigInteger, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes.tables import ObjectRow, ObjectVersionRow


async def stored_bytes(session: AsyncSession, owner: AccountId) -> int:
    """Every saved text of every note, as the database keeps it."""
    size = func.sum(func.pg_column_size(ObjectVersionRow.content))
    query = (
        select(cast(func.coalesce(size, 0), BigInteger))
        .join(ObjectRow, ObjectRow.id == ObjectVersionRow.object_id)
        .where(ObjectRow.owner_id == owner)
    )
    return (await session.execute(query)).scalar_one()
