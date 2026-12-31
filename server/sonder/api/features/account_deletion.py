"""Endpoints to delete the signed-in person's account for good."""

from fastapi import APIRouter, FastAPI, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict, SecretStr

from sonder.accounts.service import TooManyAttemptsError, WrongCredentialsError
from sonder.api.session import Owner, SessionCookie
from sonder.database.service import Database
from sonder.library.account_deletion_service import AccountDeletion
from sonder.settings import Settings

# The local backups of a hosted server, which are newer ones, go after a week.
_LOCAL_BACKUP_DAYS = 8


class DeletionNotice(BaseModel):
    """What is true after deleting, for the person to read first."""

    model_config = ConfigDict(frozen=True)

    # How long a hosted server's backups still hold the account. Nothing on
    # your own copy, whose backups are files that only you remove.
    backup_days: int | None


class Confirmation(BaseModel):
    model_config = ConfigDict(frozen=True)

    password: SecretStr


def add_routes_with_settings(
    app: FastAPI, database: Database, settings: Settings
) -> None:
    router = APIRouter(prefix="/account", tags=["account"])
    deletion = AccountDeletion(database)
    cookie = SessionCookie(secure=settings.secure_cookie)
    days = max(settings.backup_days, _LOCAL_BACKUP_DAYS)
    notice = DeletionNotice(backup_days=days if settings.hosted else None)

    @router.get("/deletion")
    async def about() -> DeletionNotice:
        return notice

    @router.post(
        "/delete",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={
            status.HTTP_403_FORBIDDEN: {},
            status.HTTP_429_TOO_MANY_REQUESTS: {},
        },
    )
    async def delete(
        confirmation: Confirmation,
        owner: Owner,
        request: Request,
        response: Response,
    ) -> None:
        address = request.client.host if request.client else "unknown"
        try:
            await deletion.delete(owner, confirmation.password, address)
        except TooManyAttemptsError:
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "Too many wrong tries. Wait 15 minutes, then try again.",
            ) from None
        except WrongCredentialsError:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Wrong password.") from None
        cookie.clear(response)

    app.include_router(router)
