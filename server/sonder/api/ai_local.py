"""Endpoints for the local model: whether it runs, and which one to use."""

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from sonder.ai_gateway.service import LocalSettings, LocalStatus
from sonder.api.session import Owner


class LocalChoice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str = Field(max_length=64)


def ai_local_router(local: LocalSettings) -> APIRouter:
    router = APIRouter(prefix="/ai/local", tags=["ai"])

    @router.get("")
    async def local_status(owner: Owner) -> LocalStatus:
        return await local.status(owner)

    @router.put("")
    async def choose_local_model(choice: LocalChoice, owner: Owner) -> LocalStatus:
        return await local.choose(owner, choice.model)

    return router
