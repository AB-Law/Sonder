"""How much one account may keep on a hosted server. See storage.md."""

import asyncio
from pathlib import Path

from sonder.accounts.service import AccountId
from sonder.database.owned_rows_service import owned_bytes
from sonder.database.service import Database
from sonder.notes.size_service import stored_bytes
from sonder.settings import Settings

_MEGABYTE = 1024 * 1024
# Saved versions are counted by their text. Paragraphs and their numbers for
# search are made from that text, and grow with it.
_COUNTED_BY_THEIR_TEXT = {"object_version", "passage", "passage_embedding"}


class StorageFullError(Exception):
    """Nothing was stored."""

    def __init__(self) -> None:
        super().__init__("There is no room left in your account for this.")


class Storage:
    """Counts an account's notes, files, waiting imports and other rows."""

    def __init__(self, database: Database, settings: Settings) -> None:
        self._database = database
        self._files = settings.files_dir
        # Your own copy has no limit: the disk is yours.
        megabytes = settings.storage_limit_mb
        self._limit = megabytes * _MEGABYTE if settings.hosted else None

    async def room(self, owner: AccountId) -> int | None:
        """The bytes still free, never below 0. None when there is no limit."""
        if self._limit is None:
            return None
        async with self._database.transaction() as session:
            used = await stored_bytes(session, owner)
            used += await owned_bytes(session, owner, skip=_COUNTED_BY_THEIR_TEXT)
        used += await asyncio.to_thread(_file_bytes, self._folders(owner))
        return max(self._limit - used, 0)

    async def check(self, owner: AccountId, more: int) -> None:
        """Raises StorageFullError if this many bytes more do not fit."""
        room = await self.room(owner)
        if room is not None and (room == 0 or more > room):
            raise StorageFullError

    def _folders(self, owner: AccountId) -> tuple[Path, Path]:
        account = str(int(owner))
        return self._files / account, self._files / "imports" / account


def _file_bytes(folders: tuple[Path, ...]) -> int:
    total = 0
    for folder in folders:
        for path in folder.glob("*"):
            try:
                total += path.stat().st_size
            except FileNotFoundError:
                continue  # Deleted while it was being counted.
    return total
