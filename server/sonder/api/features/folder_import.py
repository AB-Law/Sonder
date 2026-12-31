"""Endpoints to import a zipped folder of Markdown, and to see how it went."""

from typing import Annotated

from fastapi import APIRouter, FastAPI, Query, Request, status
from fastapi.responses import JSONResponse

from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.library.folder_import_service import (
    FolderImports,
    FolderRefusedError,
    ImportReport,
    ImportRunningError,
    NoMarkdownError,
    NotAZipError,
    ZipTooLargeError,
)
from sonder.library.storage_service import Storage
from sonder.settings import Settings

_CODES: dict[type[FolderRefusedError], int] = {
    NotAZipError: status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
    ZipTooLargeError: status.HTTP_413_CONTENT_TOO_LARGE,
    NoMarkdownError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    ImportRunningError: status.HTTP_409_CONFLICT,
}
# The body is the file itself, which FastAPI cannot describe from the signature.
_FILE_BODY = {
    "requestBody": {
        "required": True,
        "content": {
            "application/zip": {"schema": {"type": "string", "format": "binary"}}
        },
    }
}


async def _refused(_request: Request, error: Exception) -> JSONResponse:
    """The words of a refusal repeat nothing that was sent."""
    code = _CODES.get(type(error)) if isinstance(error, FolderRefusedError) else None
    if code is None:
        raise error
    return JSONResponse({"detail": str(error)}, status_code=code)


def folder_import_router(imports: FolderImports) -> APIRouter:
    router = APIRouter(prefix="/import/folder", tags=["import"])

    @router.post(
        "",
        status_code=status.HTTP_202_ACCEPTED,
        responses={code: {} for code in (*_CODES.values(), 507)},
        openapi_extra=_FILE_BODY,
    )
    async def start(
        owner: Owner,
        r: Request,
        file_name: Annotated[str, Query(min_length=1, max_length=255)],
        cloud_allowed: bool = False,
    ) -> ImportReport:
        return await imports.start(
            owner, file_name, r.stream(), cloud_allowed=cloud_allowed
        )

    @router.get("")
    async def last(owner: Owner) -> ImportReport | None:
        return await imports.last(owner)

    return router


def add_routes_with_settings(
    app: FastAPI, database: Database, settings: Settings
) -> None:
    app.add_exception_handler(FolderRefusedError, _refused)
    storage = Storage(database, settings)
    imports = FolderImports(database, settings.files_dir, storage)
    app.include_router(folder_import_router(imports))
