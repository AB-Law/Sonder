"""The endpoint to search the signed-in person's notes.

It is a POST so that the words are not written into access logs.
"""

from fastapi import APIRouter
from pydantic import BaseModel

from sonder.api.session import Owner
from sonder.search.meaning_service import FoundMatch, MeaningSearch, MeaningState
from sonder.search.service import SearchQuery
from sonder.spaces.service import Spaces


class FoundNote(FoundMatch):
    # The names of the spaces the note is in.
    spaces: tuple[str, ...]


class SearchReply(BaseModel):
    notes: tuple[FoundNote, ...]
    meaning: MeaningState


def search_router(search: MeaningSearch, spaces: Spaces) -> APIRouter:
    router = APIRouter(tags=["search"])

    # POST, so that the words searched for are not written into access logs.
    @router.post("/search")
    async def find(query: SearchQuery, owner: Owner) -> SearchReply:
        result = await search.search(owner, query)
        # Search and spaces share a layer, so they are put together here.
        names = await spaces.names_by_note(owner, [m.note_id for m in result.matches])
        notes = tuple(
            FoundNote(**match.model_dump(), spaces=names.get(match.note_id, ()))
            for match in result.matches
        )
        return SearchReply(notes=notes, meaning=result.meaning)

    return router
