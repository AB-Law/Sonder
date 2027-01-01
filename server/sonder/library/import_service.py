"""Loads a JSON export into an empty Sonder: all of it, or nothing."""

import asyncio
from collections.abc import Sequence
from pathlib import Path
from uuid import UUID
from zipfile import ZipFile

from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph.service import restore_graph_archive
from sonder.library import repository
from sonder.library.export_schemas import ArchivedFile, ArchivedImage, Export
from sonder.library.files import ImageFiles
from sonder.library.import_file import (
    opened,
    read_attached,
    read_export,
    read_image,
)
from sonder.library.import_schemas import DamagedExportError, Imported, NotEmptyError
from sonder.library.pdf_tables import AttachedFileRow
from sonder.library.tables import ImageRow
from sonder.notes.service import NoteError, holds_writing, restore_notes_archive
from sonder.schedule.service import holds_schedule, restore_schedule_archive
from sonder.spaces.service import SpaceError, holds_spaces, restore_spaces_archive


class Imports:
    """Brings an export back as the given owner's own."""

    def __init__(self, database: Database, folder: Path) -> None:
        self._database = database
        self._files = ImageFiles(folder)

    async def load(self, owner: AccountId, source: Path) -> Imported:
        """Raises ImportRefusedError, or OSError for a file that cannot be read."""
        with opened(source) as archive:
            export = await asyncio.to_thread(read_export, archive)
            await self._store(owner, archive, export)
        missing = sum(image.file is None for image in export.images)
        return Imported(
            notes=len(export.notes.notes),
            images=len(export.images) - missing,
            missing_images=missing,
        )

    async def _store(self, owner: AccountId, archive: ZipFile, export: Export) -> None:
        written: list[UUID] = []
        try:
            async with self._database.transaction() as session:
                await _require_empty(session, owner)
                await restore_notes_archive(session, owner, export.notes)
                await restore_graph_archive(
                    session, owner, export.graph, export.decisions
                )
                await _add_image_rows(session, owner, export.images)
                await _add_file_rows(session, owner, export.files)
                await restore_schedule_archive(session, owner, export.schedule)
                types = [kind.id for kind in export.notes.types]
                await restore_spaces_archive(session, owner, export.spaces, types)
                await self._write_images(owner, archive, export.images, written)
                await self._write_files(owner, archive, export.files, written)
        except BaseException as error:
            # The database has undone its part. The new files are undone here.
            for image_id in written:
                await self._files.remove(owner, image_id)
            if isinstance(error, IntegrityError | DataError | NoteError | SpaceError):
                raise DamagedExportError from None
            raise

    async def _write_images(
        self,
        owner: AccountId,
        archive: ZipFile,
        images: Sequence[ArchivedImage],
        written: list[UUID],
    ) -> None:
        """Adds to `written` each file that was not there before."""
        for image in images:
            if image.file is None:
                continue
            data = await asyncio.to_thread(read_image, archive, image, image.file)
            if await self._files.read(owner, image.id) is None:
                written.append(image.id)
            await self._files.write(owner, image.id, data)

    async def _write_files(
        self,
        owner: AccountId,
        archive: ZipFile,
        files: Sequence[ArchivedFile],
        written: list[UUID],
    ) -> None:
        for kept in files:
            if kept.file is None:
                continue
            data = await asyncio.to_thread(read_attached, archive, kept, kept.file)
            if await self._files.read(owner, kept.id) is None:
                written.append(kept.id)
            await self._files.write(owner, kept.id, data)


async def _add_file_rows(
    session: AsyncSession, owner: AccountId, files: Sequence[ArchivedFile]
) -> None:
    session.add_all(
        AttachedFileRow(
            id=kept.id,
            owner_id=owner,
            note_id=kept.note_id,
            name=kept.name,
            sha256=kept.sha256,
            created_at=kept.created_at,
        )
        for kept in files
    )
    await session.flush()


async def _require_empty(session: AsyncSession, owner: AccountId) -> None:
    held = (holds_writing, holds_spaces, holds_schedule)
    for holds in held:
        if await holds(session, owner):
            raise NotEmptyError


async def _add_image_rows(
    session: AsyncSession, owner: AccountId, images: Sequence[ArchivedImage]
) -> None:
    rows = (
        ImageRow(
            id=image.id,
            owner_id=owner,
            note_id=image.note_id,
            content_type=image.content_type,
            sha256=image.sha256,
            created_at=image.created_at,
        )
        for image in images
    )
    await repository.add_all(session, rows)
