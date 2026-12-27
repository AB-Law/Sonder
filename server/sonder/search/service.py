"""The public side of the search module."""

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.notes.service import NoteTextSearch, TextMatch, TextQuery
from sonder.search.schemas import SearchQuery

__all__ = ["Search", "SearchQuery", "TextMatch"]


class Search:
    """Finds the owner's notes. Another account's notes are never returned."""

    def __init__(self, database: Database) -> None:
        self._text = NoteTextSearch(database)

    async def by_words(
        self, owner: AccountId, query: SearchQuery
    ) -> tuple[TextMatch, ...]:
        return await self._text.matches(
            owner,
            TextQuery(
                words=query.words,
                type_id=query.type_id,
                created_from=query.created_from,
                created_before=query.created_before,
                limit=query.limit,
            ),
        )
