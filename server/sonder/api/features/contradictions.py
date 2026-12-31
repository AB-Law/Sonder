"""A note's possible contradictions: listing them, dismissing one and undoing it."""

from collections.abc import Awaitable
from uuid import UUID

from fastapi import APIRouter, FastAPI, HTTPException, status

from sonder.accounts.service import AccountId
from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.graph.contradiction_service import (
    Contradiction,
    ContradictionNotFoundError,
    Contradictions,
)
from sonder.notes.service import NoteReferences
from sonder.spaces.canon_service import CanonNotes


class ShownContradiction(Contradiction):
    other_name: str
    # The spaces where both notes are canon.
    space_ids: tuple[UUID, ...]


class _Lists:
    def __init__(self, database: Database, contradictions: Contradictions) -> None:
        self._canon = CanonNotes(database)
        self._notes = NoteReferences(database)
        self._contradictions = contradictions

    async def of_note(
        self, owner: AccountId, note_id: UUID
    ) -> tuple[ShownContradiction, ...]:
        """Empty for a note that is not the owner's, as for one with none."""
        beside = await self._canon.beside(owner, note_id)
        found = await self._contradictions.of_note(owner, note_id, beside)
        names = await self._notes.names(owner, {one.there.note_id for one in found})
        return tuple(
            ShownContradiction(
                **one.model_dump(),
                other_name=names[one.there.note_id],
                space_ids=beside[one.there.note_id],
            )
            for one in found
            if one.there.note_id in names
        )


async def _answered(answer: Awaitable[None]) -> None:
    try:
        await answer
    except ContradictionNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND) from None


def add_routes(app: FastAPI, database: Database) -> None:
    contradictions = Contradictions(database)
    app.include_router(_router(_Lists(database, contradictions), contradictions))


def _router(lists: _Lists, contradictions: Contradictions) -> APIRouter:
    router = APIRouter(tags=["contradictions"])

    @router.get("/notes/{note_id}/contradictions")
    async def on_note(note_id: UUID, owner: Owner) -> tuple[ShownContradiction, ...]:
        return await lists.of_note(owner, note_id)

    @router.post(
        "/contradictions/{contradiction_id}/dismissal",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def dismiss_contradiction(contradiction_id: UUID, owner: Owner) -> None:
        await _answered(contradictions.dismiss(owner, contradiction_id))

    @router.delete(
        "/contradictions/{contradiction_id}/dismissal",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def take_back_dismissal(contradiction_id: UUID, owner: Owner) -> None:
        await _answered(contradictions.take_back(owner, contradiction_id))

    return router
