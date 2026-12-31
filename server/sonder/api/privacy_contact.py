"""The address the privacy page shows. Anyone may read it, signed in or not."""

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict


class PrivacyContact(BaseModel):
    model_config = ConfigDict(frozen=True)

    # Empty when whoever runs the server has not set SONDER_CONTACT.
    contact: str


def privacy_contact_router(contact: str) -> APIRouter:
    router = APIRouter(tags=["privacy"])

    @router.get("/privacy-contact")
    async def privacy_contact() -> PrivacyContact:
        return PrivacyContact(contact=contact.strip())

    return router
