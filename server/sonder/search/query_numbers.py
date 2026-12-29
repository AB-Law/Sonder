"""Turns typed words into numbers, on the local model, without waiting long."""

import asyncio

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AccountModels, GatewayError, QueryEmbedding

# A search or question never waits longer than this for the model.
MODEL_SECONDS = 10.0


async def query_numbers(
    models: AccountModels, owner: AccountId, words: str
) -> QueryEmbedding | None:
    """None if the local model is off, missing or too slow."""
    gateway = await models.gateway(owner)
    try:
        async with asyncio.timeout(MODEL_SECONDS):
            return await gateway.embed_query(owner, words)
    except (GatewayError, TimeoutError):
        return None
