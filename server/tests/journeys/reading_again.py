"""What a journey does to read everything again, as the AI settings screen asks."""

from sonder.ai_gateway.service import AccountModels
from sonder.extraction.rebuild_service import Choice, Rebuilds, RebuildState
from tests.accounts_in_database import OWNER
from tests.journeys.copy_of_sonder import Sonder


def rebuilds(sonder: Sonder) -> Rebuilds:
    models = AccountModels(sonder.database, sonder.settings, sonder.transport)
    return Rebuilds(sonder.database, models)


async def read_again(sonder: Sonder, choice: Choice = Choice.LOCAL) -> RebuildState:
    """Start, and let the worker get as far as it can."""
    await rebuilds(sonder).start(OWNER, choice)
    await sonder.work()
    return await state_of(sonder)


async def state_of(sonder: Sonder) -> RebuildState:
    return (await rebuilds(sonder).status(OWNER)).state
