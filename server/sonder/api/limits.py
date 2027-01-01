"""What a hosted server accepts: the size of a request, and of an account."""

from collections.abc import Awaitable, Callable

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from sonder.api.session import signed_in_owner
from sonder.library.storage_service import Storage, StorageFullError

# Room for a picture and for a very long note.
MAX_BODY_BYTES = 20 * 1024 * 1024
# Reads its own body to disk, a piece at a time, up to its own limit.
_OWN_LIMIT = frozenset({"/import/folder", "/import/pdf"})
_TOO_LARGE = "This is too large to send."


class BodyLimit:
    """Stops reading a request that is too large, so it never fills the memory."""

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in _OWN_LIMIT:
            await self._app(scope, receive, send)
            return
        read = 0

        async def counted() -> Message:
            nonlocal read
            message = await receive()
            read += len(message.get("body", b""))
            if read > MAX_BODY_BYTES:
                raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, _TOO_LARGE)
            return message

        await self._app(scope, counted, send)


def require_room(storage: Storage) -> Callable[[Request], Awaitable[None]]:
    """For routes that keep what is sent. Reading and deleting are never refused."""

    async def check(request: Request) -> None:
        if request.method in ("POST", "PUT"):
            body = await request.body()
            await storage.check(signed_in_owner(request), len(body))

    return check


def storage_full(_request: Request, error: Exception) -> JSONResponse:
    if not isinstance(error, StorageFullError):
        raise error
    code = status.HTTP_507_INSUFFICIENT_STORAGE
    return JSONResponse({"detail": str(error)}, status_code=code)
