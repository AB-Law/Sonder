"""The endpoint to search the signed-in person's notes.

It is a POST so that the words are not written into access logs.
"""

from fastapi import APIRouter

from sonder.api.session import Owner
from sonder.search.service import Search, SearchQuery, TextMatch
from sonder.spaces.service import Spaces


class FoundNote(TextMatch):
    # The names of the spaces the note is in.
    spaces: tuple[str, ...]


def search_router(search: Search, spaces: Spaces) -> APIRouter:
    router = APIRouter(tags=["search"])

    # POST, so that the words searched for are not written into access logs.
    @router.post("/search")
    async def find(query: SearchQuery, owner: Owner) -> tuple[FoundNote, ...]:
        matches = await search.by_words(owner, query)
        # Search and spaces share a layer, so they are put together here.
        names = await spaces.names_by_note(owner, [m.note_id for m in matches])
        return tuple(
            FoundNote(**match.model_dump(), spaces=names.get(match.note_id, ()))
            for match in matches
        )

    return router
