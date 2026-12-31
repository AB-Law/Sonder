"""Keeps image files on disk, one folder for each owner.

A file's name is its image's UUID, so nothing a person typed reaches a path.
"""

import asyncio
from pathlib import Path
from uuid import UUID, uuid4

from sonder.accounts.service import AccountId


class ImageFiles:
    def __init__(self, root: Path) -> None:
        self._root = root

    async def write(self, owner: AccountId, image_id: UUID, data: bytes) -> None:
        await asyncio.to_thread(_write, self._path(owner, image_id), data)

    async def read(self, owner: AccountId, image_id: UUID) -> bytes | None:
        return await asyncio.to_thread(_read, self._path(owner, image_id))

    async def remove(self, owner: AccountId, image_id: UUID) -> None:
        """Only for a file with no row: never saved, or deleted."""
        path = self._path(owner, image_id)
        await asyncio.to_thread(path.unlink, missing_ok=True)

    def folder_of(self, owner: AccountId) -> Path:
        return self._root / str(int(owner))

    def _path(self, owner: AccountId, image_id: UUID) -> Path:
        return self.folder_of(owner) / str(image_id)


def _write(path: Path, data: bytes) -> None:
    """The file appears whole or not at all."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f"{path.name}.{uuid4().hex}.part")
    partial.write_bytes(data)
    partial.replace(path)


def _read(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None
