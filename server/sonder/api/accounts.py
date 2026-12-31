"""Endpoints to register, sign in, sign out and see who is signed in."""

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict

from sonder.accounts.service import (
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    Account,
    Accounts,
    Credentials,
    EmailTakenError,
    InvitationError,
    NewAccount,
    PasswordLengthError,
    RegistrationClosedError,
    TooManyAttemptsError,
    WrongCredentialsError,
)
from sonder.api.session import SessionCookie, Token, signed_in_account


class Registration(BaseModel):
    """Whether the first account is still to be made, so the app knows what to show."""

    model_config = ConfigDict(frozen=True)

    open: bool
    # On a hosted server every sign-up needs one.
    invitation_needed: bool


def _address(request: Request) -> str:
    """Where the request came from, to count wrong tries against."""
    return request.client.host if request.client else "unknown"


def _too_many() -> HTTPException:
    return HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS,
        "Too many wrong tries. Wait 15 minutes, then try again.",
    )


def accounts_router(accounts: Accounts, cookie: SessionCookie) -> APIRouter:
    router = APIRouter(prefix="/auth", tags=["accounts"])
    _add_registration_routes(router, accounts, cookie)
    _add_sign_in_routes(router, accounts, cookie)
    return router


def _add_registration_routes(
    router: APIRouter, accounts: Accounts, cookie: SessionCookie
) -> None:
    @router.get("/registration")
    async def registration() -> Registration:
        return Registration(
            open=not await accounts.is_registered(),
            invitation_needed=accounts.hosted,
        )

    @router.post(
        "/register",
        status_code=status.HTTP_201_CREATED,
        responses={
            status.HTTP_403_FORBIDDEN: {},
            status.HTTP_409_CONFLICT: {},
            status.HTTP_429_TOO_MANY_REQUESTS: {},
        },
    )
    async def register(
        new: NewAccount, request: Request, response: Response
    ) -> Account:
        try:
            signed_in = await accounts.register(new, _address(request))
        except InvitationError:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                "That invitation cannot be used. It may be used up or expired.",
            ) from None
        except TooManyAttemptsError:
            raise _too_many() from None
        except RegistrationClosedError:
            raise HTTPException(
                status.HTTP_409_CONFLICT, "This copy already has an account."
            ) from None
        except EmailTakenError:
            raise HTTPException(
                status.HTTP_409_CONFLICT, "That email already has an account."
            ) from None
        except PasswordLengthError:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                f"The password needs {PASSWORD_MIN_LENGTH} to "
                f"{PASSWORD_MAX_LENGTH} characters.",
            ) from None
        cookie.set(response, signed_in.token.get_secret_value())
        return signed_in.account


def _add_sign_in_routes(
    router: APIRouter, accounts: Accounts, cookie: SessionCookie
) -> None:
    @router.post(
        "/sign-in",
        responses={
            status.HTTP_401_UNAUTHORIZED: {},
            status.HTTP_429_TOO_MANY_REQUESTS: {},
        },
    )
    async def sign_in(
        credentials: Credentials, request: Request, response: Response
    ) -> Account:
        try:
            signed_in = await accounts.sign_in(credentials, _address(request))
        except TooManyAttemptsError:
            raise _too_many() from None
        except WrongCredentialsError:
            raise HTTPException(
                status.HTTP_401_UNAUTHORIZED, "Wrong email or password."
            ) from None
        cookie.set(response, signed_in.token.get_secret_value())
        return signed_in.account

    @router.post("/sign-out", status_code=status.HTTP_204_NO_CONTENT)
    async def sign_out(response: Response, token: Token = None) -> None:
        if token:
            await accounts.sign_out(token)
        cookie.clear(response)

    @router.get("/me", responses={status.HTTP_401_UNAUTHORIZED: {}})
    async def current(token: Token = None) -> Account:
        return await signed_in_account(accounts, token)
