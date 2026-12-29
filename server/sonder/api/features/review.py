"""The review queue: what to decide, what was decided, and merging by hand.

A plain yes, no and take back are in ../questions.py.
"""

from uuid import UUID

from fastapi import APIRouter, FastAPI, status
from pydantic import BaseModel

from sonder.accounts.service import AccountId
from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.graph.review_service import (
    Card,
    Decided,
    EditedAnswers,
    Mergeable,
    Picked,
    ReviewQueue,
)
from sonder.graph.service import Merging, linked_outside
from sonder.spaces.service import Spaces


class Waiting(Card):
    # Empty in real life.
    world_name: str


class CanMerge(Mergeable):
    world_name: str


class Review(BaseModel):
    waiting: list[Waiting]
    decided: list[Decided]


class OtherNote(BaseModel):
    note_id: UUID


class Unpick(BaseModel):
    picked_id: UUID


class ByHand(BaseModel):
    keep_id: UUID
    other_id: UUID


class _Reads:
    def __init__(self, database: Database) -> None:
        self._queue = ReviewQueue(database)
        self._spaces = Spaces(database, linked_outside)

    async def review(self, owner: AccountId) -> Review:
        names = await self._worlds(owner)
        return Review(
            waiting=[
                Waiting(**dict(x), world_name=names.get(x.world_id, ""))
                for x in await self._queue.waiting(owner)
            ],
            decided=list(await self._queue.decided(owner)),
        )

    async def mergeable(self, owner: AccountId) -> list[CanMerge]:
        names = await self._worlds(owner)
        return [
            CanMerge(**dict(x), world_name=names.get(x.world_id, ""))
            for x in await self._queue.mergeable(owner)
        ]

    async def _worlds(self, owner: AccountId) -> dict[UUID, str]:
        # A separate world has its space's ID.
        return {space.id: space.name for space in await self._spaces.all(owner)}


def add_routes(app: FastAPI, database: Database) -> None:
    router = APIRouter(prefix="/review", tags=["review"])
    _add_reads(router, _Reads(database))
    _add_edits(router, EditedAnswers(database))
    _add_by_hand(router, Merging(database))
    app.include_router(router)


def _add_reads(router: APIRouter, reads: _Reads) -> None:
    @router.get("")
    async def read(owner: Owner) -> Review:
        return await reads.review(owner)

    @router.get("/items")
    async def items(owner: Owner) -> list[CanMerge]:
        return await reads.mergeable(owner)


def _add_edits(router: APIRouter, edits: EditedAnswers) -> None:
    @router.post(
        "/questions/{suggestion_id}/approve-new-name",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def approve_new_name(suggestion_id: UUID, owner: Owner) -> None:
        await edits.approve_as_new_name(owner, suggestion_id)

    @router.post(
        "/questions/{suggestion_id}/approve-other-note",
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def approve_other_note(
        suggestion_id: UUID, other: OtherNote, owner: Owner
    ) -> Picked:
        return await edits.approve_other_note(owner, suggestion_id, other.note_id)

    @router.post(
        "/questions/{suggestion_id}/unpick",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def unpick(suggestion_id: UUID, undo: Unpick, owner: Owner) -> None:
        await edits.unpick(owner, suggestion_id, undo.picked_id)


def _add_by_hand(router: APIRouter, merging: Merging) -> None:
    @router.post(
        "/merges",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def merge(by_hand: ByHand, owner: Owner) -> None:
        await merging.merge(owner, by_hand.keep_id, by_hand.other_id)

    @router.post(
        "/items/{entity_id}/split",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def split(entity_id: UUID, owner: Owner) -> None:
        await merging.split_apart(owner, entity_id)
