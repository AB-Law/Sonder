"""Endpoints that say whether the server is running and can be used."""

from enum import StrEnum
from typing import Protocol

from fastapi import APIRouter, Response, status
from pydantic import BaseModel, ConfigDict


class Status(StrEnum):
    OK = "ok"
    UNAVAILABLE = "unavailable"


class Health(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: Status


class ReadinessCheck(Protocol):
    """Anything that can say whether it is usable. Tests pass in a fake."""

    async def is_reachable(self) -> bool: ...


def health_router(database: ReadinessCheck) -> APIRouter:
    router = APIRouter(prefix="/health", tags=["health"])

    @router.get("")
    async def alive() -> Health:
        return Health(status=Status.OK)

    @router.get(
        "/ready",
        responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": Health}},
    )
    async def ready(response: Response) -> Health:
        if await database.is_reachable():
            return Health(status=Status.OK)
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return Health(status=Status.UNAVAILABLE)

    return router
