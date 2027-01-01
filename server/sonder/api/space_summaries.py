"""The spaces as a list of projects: what is in each, and what was done last."""

from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from sonder.accounts.service import AccountId
from sonder.api.session import Owner
from sonder.notes.service import ListQuery, NoteList
from sonder.spaces.membership_service import Memberships
from sonder.spaces.service import Space, Spaces

# How many of a space's latest notes are named.
_LATEST = 2


class BlockCount(BaseModel):
    model_config = ConfigDict(frozen=True)

    type_name: str
    count: int


class SpaceSummary(BaseModel):
    model_config = ConfigDict(frozen=True)

    space: Space
    # Every note in it.
    notes: int
    # How many each overview block lists.
    contents: tuple[BlockCount, ...]
    # The names of the notes edited last. Empty names are notes with no words.
    latest: tuple[str, ...]
    # When any of them was last edited. None for an empty space.
    edited_at: datetime | None


def space_summaries_router(
    spaces: Spaces, memberships: Memberships, notes: NoteList
) -> APIRouter:
    router = APIRouter(tags=["spaces"])

    async def summary(owner: AccountId, space: Space) -> SpaceSummary:
        ids = await memberships.notes_in(owner, space.id)
        latest = await notes.page(owner, ListQuery(only_ids=ids, limit=_LATEST))
        blocks = await spaces.overview(owner, space.id)
        return SpaceSummary(
            space=space,
            notes=len(ids),
            contents=tuple(
                BlockCount(type_name=block.type_name, count=len(block.notes))
                for block in blocks
            ),
            latest=tuple(note.name for note in latest.notes),
            edited_at=latest.notes[0].edited_at if latest.notes else None,
        )

    # Not under /spaces, where the word would be read as a space's ID.
    @router.get("/space-summaries")
    async def summaries(owner: Owner) -> list[SpaceSummary]:
        return [await summary(owner, space) for space in await spaces.all(owner)]

    return router
