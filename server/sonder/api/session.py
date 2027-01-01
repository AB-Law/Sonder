"""The sign-in cookie, and the rule that nothing else is open without it."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated
from urllib.parse import unquote

from fastapi import Cookie, Depends, HTTPException, Request, Response, status

from sonder.accounts.service import (
    SIGN_IN_LASTS,
    Account,
    AccountId,
    Accounts,
)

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
        "/privacy-contact",
    }
)

# The app names the account its screen belongs to, by email, URL encoded. The
# cookie is shared by every tab, so an old tab could otherwise write what one
# account typed into another that signed in since.
ACCOUNT_HEADER = "Sonder-Account"
# Set on the refusal, so the app knows to open itself again.
CHANGED_HEADER = "Sonder-Account-Changed"

_READS = frozenset({"GET", "HEAD", "OPTIONS"})
# What a browser calls a page that is not this app's.
_OTHER_PAGES = frozenset({"cross-site", "same-site"})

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


def _check_same_account(request: Request, account: Account) -> None:
    """Refuses a request made for an account the cookie no longer belongs to."""
    meant = request.headers.get(ACCOUNT_HEADER)
    if meant is not None and unquote(meant) != account.email:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Another account is signed in to this browser now.",
            headers={CHANGED_HEADER: "true"},
        )


def _check_same_origin(request: Request) -> None:
    """Refuses a change that a browser sends from another site's page.

    The cookie's own rule lets through another address under the same domain.
    A program that is not a browser sends no such header, and has no cookie.
    """
    changes = request.method not in _READS
    if changes and request.headers.get("sec-fetch-site") in _OTHER_PAGES:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not from another site.")


def require_sign_in(accounts: Accounts) -> Callable[..., Awaitable[None]]:
    """A check that the app runs before every route.

    It keeps the account on the request, so a route does not look it up again.
    """

    async def check(request: Request, token: Token = None) -> None:
        _check_same_origin(request)
        if request.url.path not in PUBLIC_PATHS:
            account = await signed_in_account(accounts, token)
            _check_same_account(request, account)
            request.state.account = account

    return check


def signed_in_owner(request: Request) -> AccountId:
    """Who is asking. A route on a public path has nobody, and is refused."""
    account = getattr(request.state, "account", None)
    if not isinstance(account, Account):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in first.")
    return account.id


# What a route takes to work only with the signed-in person's own things.
Owner = Annotated[AccountId, Depends(signed_in_owner)]
