"""Endpoints for the bin: delete a note, look in the bin, restore, empty."""

from uuid import UUID

from fastapi import APIRouter, FastAPI, status

from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.graph.service import linked_outside
from sonder.library.bin_schemas import BinList, Restored
from sonder.library.bin_service import Bin

NOT_FOUND = status.HTTP_404_NOT_FOUND
NO_CONTENT = status.HTTP_204_NO_CONTENT


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(Bin(database, linked_outside)))


def _router(bin_: Bin) -> APIRouter:
    router = APIRouter(tags=["bin"])

    @router.post(
        "/notes/{note_id}/bin", status_code=NO_CONTENT, responses={NOT_FOUND: {}}
    )
    async def put(note_id: UUID, owner: Owner) -> None:
        await bin_.put(owner, note_id)

    @router.get("/bin")
    async def all_notes(owner: Owner) -> BinList:
        return await bin_.all(owner)

    @router.post("/bin/{note_id}/restore", responses={NOT_FOUND: {}})
    async def restore(note_id: UUID, owner: Owner) -> Restored:
        return await bin_.restore(owner, note_id)

    @router.delete("/bin/{note_id}", status_code=NO_CONTENT)
    async def destroy(note_id: UUID, owner: Owner) -> None:
        await bin_.destroy(owner, note_id)

    return router
