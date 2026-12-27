"""Endpoints for tags and collections. The two work the same way."""

from uuid import UUID

from fastapi import APIRouter, status

from sonder.api.session import Owner
from sonder.notes.service import Group, GroupedNote, NewGroup, NoteGroups

NOT_FOUND = status.HTTP_404_NOT_FOUND
CONFLICT = status.HTTP_409_CONFLICT
NO_CONTENT = status.HTTP_204_NO_CONTENT


def groups_router(groups: NoteGroups, plural: str) -> APIRouter:
    """The routes under /tags or /collections, as `plural` says."""
    router = APIRouter(tags=[plural])
    _add_group_routes(router, groups, f"/{plural}")
    _add_member_routes(router, groups, f"/{plural}/{{group_id}}/notes")
    _add_note_routes(router, groups, f"/notes/{{note_id}}/{plural}")
    return router


def _add_group_routes(router: APIRouter, groups: NoteGroups, path: str) -> None:
    @router.get(path)
    async def all_groups(owner: Owner) -> list[Group]:
        return await groups.all(owner)

    @router.post(path, status_code=status.HTTP_201_CREATED, responses={CONFLICT: {}})
    async def create(new: NewGroup, owner: Owner) -> Group:
        return await groups.create(owner, new)

    @router.delete(
        f"{path}/{{group_id}}", status_code=NO_CONTENT, responses={NOT_FOUND: {}}
    )
    async def remove(group_id: UUID, owner: Owner) -> None:
        await groups.remove(owner, group_id)


def _add_member_routes(router: APIRouter, groups: NoteGroups, path: str) -> None:
    @router.get(path, responses={NOT_FOUND: {}})
    async def notes(group_id: UUID, owner: Owner) -> list[GroupedNote]:
        return await groups.notes(owner, group_id)

    @router.put(
        f"{path}/{{note_id}}", status_code=NO_CONTENT, responses={NOT_FOUND: {}}
    )
    async def add_note(group_id: UUID, note_id: UUID, owner: Owner) -> None:
        await groups.add_note(owner, group_id, note_id)

    @router.delete(
        f"{path}/{{note_id}}", status_code=NO_CONTENT, responses={NOT_FOUND: {}}
    )
    async def remove_note(group_id: UUID, note_id: UUID, owner: Owner) -> None:
        await groups.remove_note(owner, group_id, note_id)


def _add_note_routes(router: APIRouter, groups: NoteGroups, path: str) -> None:
    @router.get(path, responses={NOT_FOUND: {}})
    async def of_note(note_id: UUID, owner: Owner) -> list[Group]:
        return await groups.of_note(owner, note_id)
