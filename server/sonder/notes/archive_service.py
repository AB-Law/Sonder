"""Gathers everything one owner has written, for an export."""

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.notes import archive_repository, type_repository
from sonder.notes.archive_schemas import NotesArchive
from sonder.notes.group_schemas import GroupKind


async def read_notes_archive(session: AsyncSession, owner: AccountId) -> NotesArchive:
    """Give it a snapshot session, so the parts agree with each other."""
    tags = await archive_repository.groups(session, owner, GroupKind.TAG)
    collections = await archive_repository.groups(session, owner, GroupKind.COLLECTION)
    return NotesArchive(
        types=tuple(await type_repository.all_types(session, owner)),
        notes=tuple(await archive_repository.notes(session, owner)),
        tags=tuple(tags),
        collections=tuple(collections),
        daily_pages=tuple(await archive_repository.daily_pages(session, owner)),
        inbox=tuple(await archive_repository.inbox(session, owner)),
    )
