"""A note's related notes, and undoing "Not related". Removing one is in links.py."""

from uuid import UUID

from fastapi import APIRouter, FastAPI, status

from sonder.accounts.service import AccountId
from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.extraction.related_state_service import NoteState, RelatedStates
from sonder.graph.related_service import RelatedNote, RelatedNotes
from sonder.graph.related_undo_service import NewRelated, RelatedUndo
from sonder.graph.schemas import Frozen
from sonder.notes.service import (
    NotePrivacy,
    NoteTypes,
    PrivacyLevel,
    note_kinds,
)


class ListedRelated(RelatedNote):
    # "Journal", "Inbox" or the note's type. Empty for a plain note.
    kind_name: str


class NoteRelated(Frozen):
    """Related notes, and where AI is with looking for them."""

    state: NoteState
    related: tuple[ListedRelated, ...]


class _Lists:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._privacy = NotePrivacy(database)
        self._states = RelatedStates(database)
        self._related = RelatedNotes(database)
        self._types = NoteTypes(database)

    async def of_note(self, owner: AccountId, note_id: UUID) -> NoteRelated:
        level = (await self._privacy.get(owner, note_id)).level
        state = (
            NoteState.NO_AI
            if level is PrivacyLevel.NO_AI
            else await self._states.of_note(owner, note_id)
        )
        found = await self._related.of_note(owner, note_id)
        ids = [one.note_id for one in found]
        kinds = await note_kinds(self._database, owner, ids)
        names = {str(t.id): t.name for t in await self._types.all(owner)}
        names |= {"journal": "Journal", "inbox": "Inbox"}
        return NoteRelated(
            state=state,
            related=tuple(
                ListedRelated(
                    **one.model_dump(),
                    kind_name=names.get(kinds.get(one.note_id, ""), ""),
                )
                for one in found
            ),
        )


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(_Lists(database), RelatedUndo(database)))


def _router(lists: _Lists, undo: RelatedUndo) -> APIRouter:
    router = APIRouter(prefix="/notes/{note_id}/related", tags=["related"])

    @router.get("", responses={status.HTTP_404_NOT_FOUND: {}})
    async def list_related(note_id: UUID, owner: Owner) -> NoteRelated:
        return await lists.of_note(owner, note_id)

    @router.post(
        "",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def put_back(note_id: UUID, removed: NewRelated, owner: Owner) -> None:
        await undo.put_back(owner, note_id, removed)

    return router
