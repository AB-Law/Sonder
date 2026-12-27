"""Endpoints to read and change the theme and time zone."""

from fastapi import APIRouter

from sonder.accounts.service import Accounts, Preferences
from sonder.api.session import Owner


def preferences_router(accounts: Accounts) -> APIRouter:
    router = APIRouter(prefix="/preferences", tags=["preferences"])

    @router.get("")
    async def current(owner: Owner) -> Preferences:
        return await accounts.preferences(owner)

    @router.put("")
    async def change(chosen: Preferences, owner: Owner) -> Preferences:
        await accounts.set_preferences(owner, chosen)
        return chosen

    return router
