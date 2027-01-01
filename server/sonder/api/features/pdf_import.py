"""Endpoints to import a PDF, and to open the files kept with a note."""

from typing import Annotated
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.responses import JSONResponse

from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.library.folder_import_service import ImportReport
from sonder.library.pdf_import_service import (
    MAX_PDF_BYTES,
    AttachedFile,
    DamagedPdfError,
    LockedPdfError,
    NotAPdfError,
    PdfImports,
    PdfRefusedError,
    PdfTooLargeError,
    ScannedPdfError,
)
from sonder.library.storage_service import Storage
from sonder.settings import Settings

_CODES: dict[type[PdfRefusedError], int] = {
    NotAPdfError: status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
    PdfTooLargeError: status.HTTP_413_CONTENT_TOO_LARGE,
    DamagedPdfError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    LockedPdfError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    ScannedPdfError: status.HTTP_422_UNPROCESSABLE_CONTENT,
}
# The body is the file itself, which FastAPI cannot describe from the signature.
_FILE_BODY = {
    "requestBody": {
        "required": True,
        "content": {
            "application/pdf": {"schema": {"type": "string", "format": "binary"}}
        },
    }
}


async def _refused(_request: Request, error: Exception) -> JSONResponse:
    """The words of a refusal repeat nothing that was sent."""
    code = _CODES.get(type(error)) if isinstance(error, PdfRefusedError) else None
    if code is None:
        raise error
    return JSONResponse({"detail": str(error)}, status_code=code)


async def _body_within_limit(request: Request) -> bytes:
    """Stops reading a file that is too big, so it never fills the memory."""
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_PDF_BYTES:
            raise PdfTooLargeError
    return bytes(data)


def pdf_router(pdfs: PdfImports, storage: Storage) -> APIRouter:
    router = APIRouter(tags=["import"])

    @router.post(
        "/import/pdf",
        status_code=status.HTTP_201_CREATED,
        responses={code: {} for code in (*_CODES.values(), 409, 507)},
        openapi_extra=_FILE_BODY,
    )
    async def start_pdf(
        owner: Owner,
        r: Request,
        file_name: Annotated[str, Query(min_length=1, max_length=255)],
        cloud_allowed: bool = False,
    ) -> ImportReport:
        data = await _body_within_limit(r)
        await storage.check(owner, len(data))
        return await pdfs.add(owner, file_name, data, cloud_allowed=cloud_allowed)

    @router.get("/notes/{note_id}/files")
    async def files_of_note(note_id: UUID, owner: Owner) -> list[AttachedFile]:
        return await pdfs.of_note(owner, note_id)

    @router.get(
        "/files/{file_id}",
        response_class=Response,
        responses={
            status.HTTP_200_OK: {
                "content": {
                    "application/pdf": {
                        "schema": {"type": "string", "format": "binary"}
                    }
                }
            },
            status.HTTP_404_NOT_FOUND: {},
        },
    )
    async def open_file(file_id: UUID, owner: Owner) -> Response:
        found = await pdfs.read(owner, file_id)
        if found is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "There is no such file.")
        kept, data = found
        name = quote(kept.name, safe="")
        return Response(
            data,
            media_type="application/pdf",
            headers={
                # The browser must not guess another type, or share its copy.
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "private, no-cache",
                "Content-Disposition": f"inline; filename*=UTF-8''{name}",
            },
        )

    return router


def add_routes_with_settings(
    app: FastAPI, database: Database, settings: Settings
) -> None:
    app.add_exception_handler(PdfRefusedError, _refused)
    storage = Storage(database, settings)
    pdfs = PdfImports(database, settings.files_dir)
    app.include_router(pdf_router(pdfs, storage))
