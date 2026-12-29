"""Endpoints for the model you run yourself. Its key only goes in."""

from fastapi import APIRouter
from pydantic import BaseModel

from sonder.ai_gateway.service import (
    KeyCheckResult,
    LocalSettings,
    LocalStatus,
    ServerAddress,
    ServerChoice,
    ServerModels,
)
from sonder.api.session import Owner


class ServerCheck(BaseModel):
    result: KeyCheckResult


def ai_local_router(local: LocalSettings) -> APIRouter:
    router = APIRouter(prefix="/ai/local", tags=["ai"])

    @router.get("")
    async def local_status(owner: Owner) -> LocalStatus:
        return await local.status(owner)

    @router.put("")
    async def choose_local_model(choice: ServerChoice, owner: Owner) -> LocalStatus:
        return await local.choose(owner, choice)

    @router.post("/models")
    async def local_models(at: ServerAddress, owner: Owner) -> ServerModels:
        return ServerModels(models=await local.models(owner, at))

    @router.post("/test")
    async def test_local_model(choice: ServerChoice, owner: Owner) -> ServerCheck:
        return ServerCheck(result=await local.test(owner, choice))

    return router
