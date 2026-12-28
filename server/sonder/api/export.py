"""Endpoints to download everything you have, as Markdown or as JSON."""

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, status
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from sonder.accounts.service import AccountId
from sonder.api.session import Owner
from sonder.library.service import ExportFormat, Exports

_ZIP = {
    "content": {"application/zip": {"schema": {"type": "string", "format": "binary"}}}
}


async def _download(
    exports: Exports, owner: AccountId, kind: ExportFormat
) -> FileResponse:
    """The zip is made in a temporary file, which is deleted once it is sent."""
    with NamedTemporaryFile(suffix=".zip", delete=False) as made:
        path = Path(made.name)
    try:
        await exports.write(owner, kind, path)
    except BaseException:
        await asyncio.to_thread(path.unlink, missing_ok=True)
        raise
    return FileResponse(
        path,
        media_type="application/zip",
        filename=f"sonder-{kind}-{datetime.now(UTC):%Y-%m-%d}.zip",
        headers={"Cache-Control": "no-store"},
        background=BackgroundTask(path.unlink, missing_ok=True),
    )


def export_router(exports: Exports) -> APIRouter:
    router = APIRouter(prefix="/export", tags=["export"])

    @router.get(
        "/markdown", response_class=FileResponse, responses={status.HTTP_200_OK: _ZIP}
    )
    async def markdown(owner: Owner) -> FileResponse:
        return await _download(exports, owner, ExportFormat.MARKDOWN)

    @router.get(
        "/json", response_class=FileResponse, responses={status.HTTP_200_OK: _ZIP}
    )
    async def json(owner: Owner) -> FileResponse:
        return await _download(exports, owner, ExportFormat.JSON)

    return router
