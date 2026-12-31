"""Endpoints to add an image to a note and to read it back."""

from uuid import UUID

from fastapi import APIRouter, Request, Response, status
from fastapi.responses import JSONResponse

from sonder.api.session import Owner
from sonder.library.service import (
    MAX_IMAGE_BYTES,
    ImageError,
    ImageIdReusedError,
    ImageNoteNotFoundError,
    ImageNotFoundError,
    Images,
    ImageTooLargeError,
    NotAnImageError,
)
from sonder.library.storage_service import Storage

# The status and words for each refusal. None repeats what was sent.
_REFUSALS: dict[type[ImageError], tuple[int, str]] = {
    ImageNoteNotFoundError: (status.HTTP_404_NOT_FOUND, "There is no such note."),
    ImageNotFoundError: (status.HTTP_404_NOT_FOUND, "There is no such image."),
    ImageIdReusedError: (
        status.HTTP_409_CONFLICT,
        "A different image already has this ID.",
    ),
    ImageTooLargeError: (
        status.HTTP_413_CONTENT_TOO_LARGE,
        "An image can be up to 10 MB.",
    ),
    NotAnImageError: (
        status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        "This is not a PNG, JPEG, GIF or WebP image.",
    ),
}

# The body is the file itself, which FastAPI cannot describe from the signature.
_FILE_BODY = {
    "requestBody": {
        "required": True,
        "content": {
            "application/octet-stream": {
                "schema": {"type": "string", "format": "binary"}
            }
        },
    }
}


async def image_refused(_request: Request, error: Exception) -> JSONResponse:
    """Turns what the library module raises about images into a reply."""
    for refusal, (code, words) in _REFUSALS.items():
        if isinstance(error, refusal):
            return JSONResponse({"detail": words}, status_code=code)
    raise error


async def _body_within_limit(request: Request) -> bytes:
    """Stops reading a file that is too big, so it never fills the memory."""
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_IMAGE_BYTES:
            raise ImageTooLargeError
    return bytes(data)


def images_router(images: Images, storage: Storage) -> APIRouter:
    router = APIRouter(tags=["images"])

    @router.put(
        "/notes/{note_id}/images/{image_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={
            status.HTTP_404_NOT_FOUND: {},
            status.HTTP_409_CONFLICT: {},
            status.HTTP_413_CONTENT_TOO_LARGE: {},
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE: {},
            status.HTTP_507_INSUFFICIENT_STORAGE: {},
        },
        openapi_extra=_FILE_BODY,
    )
    async def add(note_id: UUID, image_id: UUID, owner: Owner, r: Request) -> None:
        data = await _body_within_limit(r)
        await storage.check(owner, len(data))
        await images.add(owner, note_id, image_id, data)

    @router.get(
        "/images/{image_id}",
        response_class=Response,
        responses={
            status.HTTP_200_OK: {
                "content": {
                    "image/*": {"schema": {"type": "string", "format": "binary"}}
                }
            },
            status.HTTP_404_NOT_FOUND: {},
        },
    )
    async def read(image_id: UUID, owner: Owner) -> Response:
        image = await images.read(owner, image_id)
        return Response(
            image.data,
            media_type=image.kind,
            headers={
                # The browser must not guess another type, or share its copy.
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "private, max-age=31536000, immutable",
            },
        )

    return router
