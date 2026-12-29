"""The endpoint that lists the signed-in person's notes."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query, status
from pydantic import BaseModel, ConfigDict, Field

from sonder.api.session import Owner
from sonder.notes.service import (
    LinkChoices,
    ListOrder,
    ListQuery,
    NoteChoices,
    NoteList,
    NotePage,
)


class NameSearch(BaseModel):
    model_config = ConfigDict(frozen=True)

    # Empty finds the notes edited last.
    name: Annotated[str, Field(max_length=200, pattern=r"^[^\x00]*$")] = ""
    limit: Annotated[int, Field(ge=1, le=20)] = 10
    # The note being linked from. Only notes of its world are found.
    from_note_id: UUID | None = None


class ListParameters(BaseModel):
    model_config = ConfigDict(frozen=True)

    order: ListOrder = ListOrder.RECENT
    # A type's ID, or "none" for the notes without one.
    type: UUID | Literal["none"] | None = None
    label: UUID | None = None
    collection: UUID | None = None
    after: Annotated[str | None, Field(max_length=2000)] = None
    limit: Annotated[int, Field(ge=1, le=100)] = 50

    def as_query(self) -> ListQuery:
        return ListQuery(
            order=self.order,
            type_id=self.type if isinstance(self.type, UUID) else None,
            untyped=self.type == "none",
            label_id=self.label,
            collection_id=self.collection,
            after=self.after,
            limit=self.limit,
        )


def note_list_router(notes: NoteList, choices: NoteChoices) -> APIRouter:
    router = APIRouter(prefix="/notes", tags=["notes"])

    @router.get("", responses={status.HTTP_422_UNPROCESSABLE_CONTENT: {}})
    async def listing(
        parameters: Annotated[ListParameters, Query()], owner: Owner
    ) -> NotePage:
        return await notes.page(owner, parameters.as_query())

    # POST, so that the words typed are not written into access logs.
    @router.post("/find-by-name")
    async def find_by_name(search: NameSearch, owner: Owner) -> LinkChoices:
        return await choices.by_name(
            owner, search.name, search.limit, search.from_note_id
        )

    return router
