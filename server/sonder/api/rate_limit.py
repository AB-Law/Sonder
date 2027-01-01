"""How often one account may call a hosted server.

Counted in memory, in the one API process, so a restart forgets. The web app
sends a refused save again later, so nothing written is lost.
"""

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from math import ceil
from time import monotonic

from fastapi import HTTPException, Request, status

from sonder.accounts.service import AccountId


@dataclass(frozen=True)
class Allowance:
    """The most calls within any stretch of this many seconds."""

    most: int
    seconds: int


# Far above what one person's writing and reading makes.
EVERYTHING = Allowance(600, 60)
# Each of these makes or reads a whole zip or PDF, which takes disk and memory.
HEAVY = {
    "/export/": Allowance(6, 600),
    "/import/": Allowance(20, 600),
}
_TOO_OFTEN = "That is too often. Wait a little, then try again."


class RateLimit:
    def __init__(self, clock: Callable[[], float] = monotonic) -> None:
        self._clock = clock
        self._calls: dict[tuple[AccountId, str], deque[float]] = {}

    def __call__(self, request: Request, owner: AccountId) -> None:
        """Counts this call, or refuses it with 429. A refused one is not counted."""
        self._count(owner, "", EVERYTHING)
        if request.method == "GET" and request.url.path == "/import/folder":
            return  # Only asks how far an import is.
        for start, allowance in HEAVY.items():
            if request.url.path.startswith(start):
                self._count(owner, start, allowance)

    def _count(self, owner: AccountId, name: str, allowance: Allowance) -> None:
        now = self._clock()
        calls = self._calls.setdefault((owner, name), deque())
        while calls and calls[0] <= now - allowance.seconds:
            calls.popleft()
        if len(calls) >= allowance.most:
            wait = ceil(calls[0] + allowance.seconds - now)
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                _TOO_OFTEN,
                headers={"Retry-After": str(wait)},
            )
        calls.append(now)
