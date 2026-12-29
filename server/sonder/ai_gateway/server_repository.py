"""Writes and reads `ai_server`, always for one owner."""

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.schemas import MessageType
from sonder.ai_gateway.server_tables import AiServerRow
from sonder.ai_gateway.servers import Server


async def saved(session: AsyncSession, owner: AccountId) -> Server | None:
    row = await session.get(AiServerRow, owner)
    if row is None:
        return None
    return Server(
        address=row.address,
        message_type=MessageType(row.message_type),
        model=row.model,
        thinking=row.thinking,
        confirmed=row.confirmed,
        locked_key=row.locked_key,
        key_last_four=row.key_last_four,
    )


async def save(session: AsyncSession, owner: AccountId, server: Server) -> None:
    await session.merge(AiServerRow(owner_id=owner, **server.model_dump()))
