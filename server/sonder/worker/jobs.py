"""What the worker does for each job. Every one must be safe to run twice."""

import logging
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.notes.service import NoteSaved

logger = logging.getLogger(__name__)


async def note_saved(owner_id: str, note_id: str, version_id: str) -> None:
    """Nothing reads new text yet, so this only records that it arrived."""
    saved = NoteSaved(
        owner_id=AccountId(int(owner_id)),
        note_id=UUID(note_id),
        version_id=UUID(version_id),
    )
    logger.info("Note %s has a new version %s", saved.note_id, saved.version_id)
