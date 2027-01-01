"""The endpoint that lists the signed-in person's notes."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query, status
from pydantic import BaseModel, ConfigDict, Field

from sonder.accounts.service import AccountId
from sonder.api.session import Owner
from sonder.notes.service import (
    LinkChoices,
    ListOrder,
    ListQuery,
    NoteChoices,
    NoteList,
    NotePage,
)
from sonder.spaces.membership_service import Memberships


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
    # A space's ID, or "none" for the notes in no space.
    space: UUID | Literal["none"] | None = None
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


async def _listed(
    notes: NoteList,
    memberships: Memberships,
    owner: AccountId,
    parameters: ListParameters,
) -> NotePage:
    """A page of the list, narrowed by space, and each note with its spaces.

    The notes know nothing of spaces, so the two meet here.
    """
    query = parameters.as_query()
    space = parameters.space
    if isinstance(space, UUID):
        ids = await memberships.notes_in(owner, space)
        query = query.model_copy(update={"only_ids": ids})
    elif space == "none":
        ids = await memberships.notes_in(owner)
        query = query.model_copy(update={"without_ids": ids})
    page = await notes.page(owner, query)
    names = await memberships.all_names_of(owner, [note.id for note in page.notes])
    shown = tuple(
        note.model_copy(update={"spaces": tuple(names.get(note.id, []))})
        for note in page.notes
    )
    return page.model_copy(update={"notes": shown})


def note_list_router(
    notes: NoteList, choices: NoteChoices, memberships: Memberships
) -> APIRouter:
    router = APIRouter(prefix="/notes", tags=["notes"])

    @router.get("", responses={status.HTTP_422_UNPROCESSABLE_CONTENT: {}})
    async def listing(
        parameters: Annotated[ListParameters, Query()], owner: Owner
    ) -> NotePage:
        return await _listed(notes, memberships, owner, parameters)

    # POST, so that the words typed are not written into access logs.
    @router.post("/find-by-name")
    async def find_by_name(search: NameSearch, owner: Owner) -> LinkChoices:
        return await choices.by_name(
            owner, search.name, search.limit, search.from_note_id
        )

    return router
