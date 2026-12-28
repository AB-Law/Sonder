"""What the worker does for each job. Every one must be safe to run twice."""

import logging
from collections.abc import Awaitable, Callable
from pathlib import Path
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.library.service import remove_image_file
from sonder.notes.service import NoteDeleted, NoteSaved

logger = logging.getLogger(__name__)


async def note_saved(owner_id: str, note_id: str, version_id: str) -> None:
    """Nothing reads new text yet, so this only records that it arrived."""
    saved = NoteSaved(
        owner_id=AccountId(int(owner_id)),
        note_id=UUID(note_id),
        version_id=UUID(version_id),
    )
    logger.info("Note %s has a new version %s", saved.note_id, saved.version_id)


async def note_deleted(owner_id: str, note_id: str) -> None:
    """Its data went with it. Nothing else is made from a note yet."""
    deleted = NoteDeleted(owner_id=AccountId(int(owner_id)), note_id=UUID(note_id))
    logger.info("Note %s was deleted", deleted.note_id)


def image_remover(files: Path) -> Callable[[str, str], Awaitable[None]]:
    """The job that removes a deleted image's file from the folder they are in."""

    async def image_removed(owner_id: str, image_id: str) -> None:
        await remove_image_file(files, AccountId(int(owner_id)), UUID(image_id))

    return image_removed
