"""Puts everything the owner has into a zip file, as JSON or as Markdown."""

import asyncio
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from uuid import UUID
from zipfile import ZIP_DEFLATED, ZipFile

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph.service import read_decisions, read_graph_archive
from sonder.library import pdf_repository, repository
from sonder.library.export_schemas import ArchivedFile, ArchivedImage, Export, World
from sonder.library.files import ImageFiles
from sonder.library.markdown_folder import markdown_files
from sonder.library.pdf_tables import AttachedFileRow
from sonder.library.schemas import ImageKind
from sonder.library.tables import ImageRow
from sonder.notes.service import read_notes_archive
from sonder.schedule.service import read_schedule_archive
from sonder.spaces.service import read_spaces_archive

JSON_NAME = "sonder.json"

_ENDINGS = {
    ImageKind.PNG: "png",
    ImageKind.JPEG: "jpg",
    ImageKind.GIF: "gif",
    ImageKind.WEBP: "webp",
}


class ExportFormat(StrEnum):
    JSON = "json"
    MARKDOWN = "markdown"


def _json_files(export: Export) -> dict[str, str]:
    return {JSON_NAME: export.model_dump_json(indent=1)}


_TEXT_FILES: dict[ExportFormat, Callable[[Export], dict[str, str]]] = {
    ExportFormat.JSON: _json_files,
    ExportFormat.MARKDOWN: markdown_files,
}


class Exports:
    """Writes the owner's own things, and nobody else's, into a zip file."""

    def __init__(self, database: Database, folder: Path) -> None:
        self._database = database
        self._files = ImageFiles(folder)

    async def write(self, owner: AccountId, kind: ExportFormat, target: Path) -> None:
        with ZipFile(target, "w", ZIP_DEFLATED) as archive:
            async with self._database.snapshot() as session:
                notes = await read_notes_archive(session, owner)
                graph = await read_graph_archive(session, owner)
                decisions = await read_decisions(session, owner)
                rows = await repository.all_of(session, owner)
                attached = await pdf_repository.all_of(session, owner)
                spaces = await read_spaces_archive(session, owner)
                schedule = await read_schedule_archive(session, owner)
            images = [await self._add_image(archive, owner, row) for row in rows]
            files = [await self._add_file(archive, owner, row) for row in attached]
            export = Export(
                exported_at=datetime.now(UTC),
                worlds=_worlds(note.world_id for note in notes.notes),
                notes=notes,
                graph=graph,
                decisions=decisions,
                images=tuple(images),
                files=tuple(files),
                spaces=spaces,
                schedule=schedule,
            )
            for name, text in _TEXT_FILES[kind](export).items():
                await asyncio.to_thread(archive.writestr, name, text)

    async def _add_file(
        self, archive: ZipFile, owner: AccountId, row: AttachedFileRow
    ) -> ArchivedFile:
        data = await self._files.read(owner, row.id)
        path = f"files/{row.id}.pdf"
        if data is not None:
            await asyncio.to_thread(archive.writestr, path, data)
        return ArchivedFile(
            id=row.id,
            note_id=row.note_id,
            name=row.name,
            sha256=row.sha256,
            created_at=row.created_at,
            file=None if data is None else path,
        )

    async def _add_image(
        self, archive: ZipFile, owner: AccountId, row: ImageRow
    ) -> ArchivedImage:
        """One at a time, so that many pictures never fill the memory."""
        data = await self._files.read(owner, row.id)
        kind = ImageKind(row.content_type)
        path = f"images/{row.id}.{_ENDINGS[kind]}"
        if data is not None:
            await asyncio.to_thread(archive.writestr, path, data)
        return ArchivedImage(
            id=row.id,
            note_id=row.note_id,
            content_type=kind,
            sha256=row.sha256,
            created_at=row.created_at,
            file=None if data is None else path,
        )


def _worlds(used: Iterable[UUID]) -> tuple[World, ...]:
    return tuple(World(id=world) for world in sorted(set(used)))
