"""Public: which model would answer in each place, to show before sending."""

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import (
    AccountModels,
    LocalState,
    LocalStatus,
    RunsOn,
)
from sonder.assistant.answer_schemas import AnsweringPlace, Frozen


class Answerer(Frozen):
    model: str
    # "anthropic", "openai", or the address of a server outside your network.
    # Empty for the model on this computer.
    company: str = ""
    # The month's cloud limit is reached.
    paused: bool = False
    # A company that is also sent the question, to find the notes. Often none.
    searched_by: str = ""


class AnsweringModels(Frozen):
    # None when it cannot be used now.
    local: Answerer | None
    cloud: Answerer | None
    # This computer whenever its model runs. None when there is no model.
    default: AnsweringPlace | None


async def answering_models(models: AccountModels, owner: AccountId) -> AnsweringModels:
    status = await models.local.status(owner)
    local = None
    if status.state is LocalState.RUNNING:
        local = Answerer(model=status.model)
    cloud = await _cloud(models, owner, status)
    default = None
    if local or cloud:
        default = AnsweringPlace.LOCAL if local else AnsweringPlace.CLOUD
    return AnsweringModels(local=local, cloud=cloud, default=default)


async def _cloud(
    models: AccountModels, owner: AccountId, status: LocalStatus
) -> Answerer | None:
    settings = await models.cloud.current(owner)
    if settings.runs_on is RunsOn.OWN_SERVER:
        if status.state is not LocalState.OUTSIDE:
            return None
        return Answerer(model=status.model, company=status.address)
    if settings.runs_on is RunsOn.COMPUTER:
        return None
    if all(key.company is not settings.company for key in settings.keys):
        return None
    spending = await models.cloud.spending(owner)
    return Answerer(
        model=settings.model,
        company=settings.company.value,
        paused=spending.paused,
        searched_by="openai" if await models.cloud.searcher(owner) else "",
    )
