"""What a hosted server accepts: the size of a request, and of an account."""

from collections.abc import Awaitable, Callable

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from sonder.api.rate_limit import RateLimit
from sonder.api.session import PUBLIC_PATHS, signed_in_owner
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


# Changes that keep nothing new, or must work with no room left.
_NEEDS_NO_ROOM = frozenset(
    {
        "/account/delete",
        "/preferences",
        "/schedule/shown",
        "/search",
        "/assistant/ask",
        "/notes/find-by-name",
        "/notes/{note_id}/privacy",
        "/notes/{note_id}/near/find",
        "/spaces/{space_id}/graph/find",
        "/graph/clusters/find",
        "/graph/finds",
    }
)
# Settings, keys and jobs: a few rows for an account, however often sent.
_NEEDS_NO_ROOM_UNDER = ("/auth/", "/ai/")
# These read their own body, to a limit of their own, and then check for room.
_CHECK_THEMSELVES = frozenset(
    {"/import/folder", "/import/pdf", "/notes/{note_id}/images/{image_id}"}
)


def _keeps_something(request: Request) -> bool:
    if request.method not in ("POST", "PUT", "PATCH"):
        return False
    # The route as it is written, with its names in braces.
    route = request.scope.get("route")
    path = route.path if isinstance(route, APIRoute) else request.url.path
    free = path in _NEEDS_NO_ROOM or path in _CHECK_THEMSELVES
    return not free and not path.startswith(_NEEDS_NO_ROOM_UNDER)


def require_room(storage: Storage) -> Callable[[Request], Awaitable[None]]:
    """Run before every route of a hosted server, so a new one is covered.

    Reading and deleting are never refused.
    """

    async def check(request: Request) -> None:
        if _keeps_something(request):
            body = await request.body()
            await storage.check(signed_in_owner(request), len(body))

    return check


def limit_use(
    storage: Storage, rate: RateLimit
) -> Callable[[Request], Awaitable[None]]:
    """How often an account may call, then whether it has room."""
    room = require_room(storage)

    async def check(request: Request) -> None:
        # A public path has no account to count against or to fill.
        if request.url.path not in PUBLIC_PATHS:
            rate(request, signed_in_owner(request))
            await room(request)

    return check


def storage_full(_request: Request, error: Exception) -> JSONResponse:
    if not isinstance(error, StorageFullError):
        raise error
    code = status.HTTP_507_INSUFFICIENT_STORAGE
    return JSONResponse({"detail": str(error)}, status_code=code)
