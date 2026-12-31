"""The "Find my views" switch, and what finding them cost this month."""

from fastapi import APIRouter, FastAPI, status

from sonder.accounts.service import AccountId
from sonder.ai_gateway.task_spending_service import TaskSpending
from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.extraction.view_switch_service import VIEWS_TASK, ViewSwitch
from sonder.graph.schemas import Frozen


class ViewFinding(Frozen):
    on: bool
    spent_microdollars: int


class ViewChoice(Frozen):
    on: bool


class _Views:
    def __init__(self, database: Database) -> None:
        self._switch = ViewSwitch(database)
        self._spending = TaskSpending(database)

    async def current(self, owner: AccountId) -> ViewFinding:
        return ViewFinding(
            on=await self._switch.is_on(owner),
            spent_microdollars=await self._spending.this_month(owner, VIEWS_TASK),
        )

    async def turn(self, owner: AccountId, choice: ViewChoice) -> None:
        await self._switch.turn(owner, on=choice.on)


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(_Views(database)))


def _router(views: _Views) -> APIRouter:
    router = APIRouter(prefix="/ai/views", tags=["ai"])

    @router.get("")
    async def view_finding(owner: Owner) -> ViewFinding:
        return await views.current(owner)

    @router.put("", status_code=status.HTTP_204_NO_CONTENT)
    async def turn_view_finding(choice: ViewChoice, owner: Owner) -> None:
        await views.turn(owner, choice)

    return router
