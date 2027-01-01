"""What the worker does for each job. Every one must be safe to run twice."""

import logging
from collections.abc import Awaitable, Callable
from pathlib import Path
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.extraction.rebuild_service import RebuildSteps, StepKey
from sonder.extraction.service import AiQueue, JobKey
from sonder.library.account_deletion_service import remove_account_files
from sonder.library.folder_import_service import FolderImports
from sonder.library.service import remove_image_file
from sonder.notes.service import NoteDeleted, NoteSaved, PrivacyChanged

logger = logging.getLogger(__name__)


async def note_deleted(owner_id: str, note_id: str) -> None:
    """Its data went with it. Nothing else is made from a note yet."""
    deleted = NoteDeleted(owner_id=AccountId(int(owner_id)), note_id=UUID(note_id))
    logger.info("Note %s was deleted", deleted.note_id)


def image_remover(files: Path) -> Callable[[str, str], Awaitable[None]]:
    """The job that removes a deleted image's file from the folder they are in."""

    async def image_removed(owner_id: str, image_id: str) -> None:
        await remove_image_file(files, AccountId(int(owner_id)), UUID(image_id))

    return image_removed


def account_remover(files: Path) -> Callable[[str], Awaitable[None]]:
    """The job that removes the files of an account that was deleted."""

    async def account_removed(owner_id: str) -> None:
        await remove_account_files(files, AccountId(int(owner_id)))

    return account_removed


def folder_importer(imports: FolderImports) -> Callable[[str, str], Awaitable[None]]:
    """The job that reads a zipped folder into notes."""

    async def import_folder(owner_id: str, run_id: str) -> None:
        await imports.run(AccountId(int(owner_id)), UUID(run_id))

    return import_folder


def note_saved(queue: AiQueue) -> Callable[[str, str, str], Awaitable[None]]:
    """The job that lines up AI work for a note with a new text."""

    async def saved_note(owner_id: str, note_id: str, version_id: str) -> None:
        saved = NoteSaved(
            owner_id=AccountId(int(owner_id)),
            note_id=UUID(note_id),
            version_id=UUID(version_id),
        )
        # The queue reads the newest version, which may be later than this one.
        await queue.note_saved(saved.owner_id, saved.note_id)

    return saved_note


def privacy_changed(queue: AiQueue) -> Callable[[str, str], Awaitable[None]]:
    """The job that follows a change to who may read a note."""

    async def changed_privacy(owner_id: str, note_id: str) -> None:
        changed = PrivacyChanged(
            owner_id=AccountId(int(owner_id)), note_id=UUID(note_id)
        )
        await queue.privacy_changed(changed.owner_id, changed.note_id)

    return changed_privacy


def search_changed(queue: AiQueue) -> Callable[[str], Awaitable[None]]:
    """The job that reads meanings again after the search model changed."""

    async def changed_search(owner_id: str) -> None:
        await queue.catch_up(AccountId(int(owner_id)))

    return changed_search


def ai_job(queue: AiQueue) -> Callable[[str, str, str, str], Awaitable[None]]:
    """The job that runs one AI task on one note."""

    async def run_ai_job(owner: str, note_id: str, task: str, ticket: str) -> None:
        key = {"owner": owner, "note_id": note_id, "task": task, "ticket": ticket}
        await queue.run(JobKey.model_validate(key))

    return run_ai_job


def rebuild_step(steps: RebuildSteps) -> Callable[[str, str, str], Awaitable[None]]:
    """The job that reads the next note into a new set of AI results."""

    async def run_rebuild_step(owner: str, set_id: str, ticket: str) -> None:
        key = {"owner": owner, "set_id": set_id, "ticket": ticket}
        await steps.run(StepKey.model_validate(key))

    return run_rebuild_step
