"""The endpoint to search the signed-in person's notes.

It is a POST so that the words are not written into access logs.
"""

from fastapi import APIRouter

from sonder.api.session import Owner
from sonder.search.service import Search, SearchQuery, TextMatch


def search_router(search: Search) -> APIRouter:
    router = APIRouter(tags=["search"])

    # POST, so that the words searched for are not written into access logs.
    @router.post("/search")
    async def find(query: SearchQuery, owner: Owner) -> tuple[TextMatch, ...]:
        return await search.by_words(owner, query)

    return router
