"""Endpoints to see and choose who may read a note."""

from uuid import UUID

from fastapi import APIRouter, status
from pydantic import BaseModel, ConfigDict

from sonder.api.session import Owner
from sonder.notes.service import NotePrivacy, PrivacyDetail, PrivacySetting


class Choosing(BaseModel):
    model_config = ConfigDict(frozen=True)

    setting: PrivacySetting


def privacy_router(privacy: NotePrivacy) -> APIRouter:
    router = APIRouter(prefix="/notes", tags=["privacy"])

    @router.get("/{note_id}/privacy", responses={status.HTTP_404_NOT_FOUND: {}})
    async def read(note_id: UUID, owner: Owner) -> PrivacyDetail:
        return await privacy.get(owner, note_id)

    @router.put("/{note_id}/privacy", responses={status.HTTP_404_NOT_FOUND: {}})
    async def choose(note_id: UUID, choosing: Choosing, owner: Owner) -> PrivacyDetail:
        return await privacy.choose(owner, note_id, choosing.setting)

    return router
