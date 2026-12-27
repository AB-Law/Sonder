"""The sign-in cookie, and the rule that nothing else is open without it."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Cookie, HTTPException, Request, Response, status

from sonder.accounts.service import SIGN_IN_LASTS, Account, Accounts

COOKIE_NAME = "sonder_session"

# Every other route needs a sign-in, including ones added later.
PUBLIC_PATHS = frozenset(
    {
        "/health",
        "/health/ready",
        "/auth/registration",
        "/auth/register",
        "/auth/sign-in",
        "/auth/sign-out",
    }
)

Token = Annotated[str | None, Cookie(alias=COOKIE_NAME)]


@dataclass(frozen=True)
class SessionCookie:
    """Writes the cookie. Scripts cannot read it and other sites cannot send it."""

    secure: bool

    def set(self, response: Response, token: str) -> None:
        response.set_cookie(
            COOKIE_NAME,
            token,
            max_age=int(SIGN_IN_LASTS.total_seconds()),
            httponly=True,
            samesite="strict",
            secure=self.secure,
        )

    def clear(self, response: Response) -> None:
        response.delete_cookie(
            COOKIE_NAME, httponly=True, samesite="strict", secure=self.secure
        )


async def signed_in_account(accounts: Accounts, token: str | None) -> Account:
    account = await accounts.signed_in(token) if token else None
    if account is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in first.")
    return account


def require_sign_in(accounts: Accounts) -> Callable[..., Awaitable[None]]:
    """A check that the app runs before every route."""

    async def check(request: Request, token: Token = None) -> None:
        if request.url.path not in PUBLIC_PATHS:
            await signed_in_account(accounts, token)

    return check
