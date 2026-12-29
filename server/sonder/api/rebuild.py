"""Endpoints for reading everything again, and keeping one of the two results."""

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from sonder.api.session import Owner
from sonder.extraction.rebuild_service import (
    Choice,
    Comparison,
    RebuildError,
    RebuildEstimates,
    RebuildOptions,
    Rebuilds,
    RebuildStatus,
)


class NewRebuild(BaseModel):
    model_config = ConfigDict(extra="forbid")

    choice: Choice


async def rebuild_refused(_request: Request, error: Exception) -> JSONResponse:
    if not isinstance(error, RebuildError):
        raise error
    return JSONResponse({"detail": str(error)}, status_code=status.HTTP_409_CONFLICT)


def rebuild_router(rebuilds: Rebuilds, estimates: RebuildEstimates) -> APIRouter:
    router = APIRouter(prefix="/ai/rebuild", tags=["ai"])
    _add_reads(router, rebuilds, estimates)
    _add_changes(router, rebuilds)
    return router


def _add_reads(
    router: APIRouter, rebuilds: Rebuilds, estimates: RebuildEstimates
) -> None:
    @router.get("")
    async def rebuild_status(owner: Owner) -> RebuildStatus:
        return await rebuilds.status(owner)

    @router.get("/options")
    async def rebuild_options(owner: Owner) -> RebuildOptions:
        """What it would take with each model, to show before starting."""
        return await estimates.options(owner)

    @router.get("/comparison", responses={status.HTTP_409_CONFLICT: {}})
    async def rebuild_comparison(owner: Owner) -> Comparison:
        return await rebuilds.compare(owner)


def _add_changes(router: APIRouter, rebuilds: Rebuilds) -> None:
    @router.post(
        "",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_409_CONFLICT: {}},
    )
    async def start_rebuild(new: NewRebuild, owner: Owner) -> None:
        await rebuilds.start(owner, new.choice)

    @router.post("/go-on", status_code=status.HTTP_204_NO_CONTENT)
    async def go_on_with_rebuild(owner: Owner) -> None:
        await rebuilds.go_on(owner)

    @router.post(
        "/accept",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_409_CONFLICT: {}},
    )
    async def accept_rebuild(owner: Owner) -> None:
        await rebuilds.accept(owner)

    @router.delete("", status_code=status.HTTP_204_NO_CONTENT)
    async def discard_rebuild(owner: Owner) -> None:
        await rebuilds.discard(owner)
