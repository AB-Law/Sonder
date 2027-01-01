"""Imports one PDF as a note, and gives the file back. The public side of that.

See pdf_import.md for the rules.
"""

import asyncio
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path, PurePosixPath
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.library import folder_import_repository as runs
from sonder.library import pdf_repository as repository
from sonder.library.editor_nodes import heading, lines, node, paragraph, text
from sonder.library.files import ImageFiles
from sonder.library.folder_import_schemas import (
    ImportReport,
    ImportRunningError,
    ImportState,
    PdfAdded,
)
from sonder.library.pdf_schemas import (
    MAX_PDF_BYTES,
    AttachedFile,
    DamagedPdfError,
    LockedPdfError,
    NotAPdfError,
    PdfRefusedError,
    PdfTooLargeError,
    ScannedPdfError,
)
from sonder.library.pdf_tables import AttachedFileRow
from sonder.library.pdf_text import PdfText, read_pdf
from sonder.notes.incoming_service import IncomingNote, receive_note
from sonder.notes.service import NoteReferences, PrivacySetting

__all__ = [
    "MAX_PDF_BYTES",
    "AttachedFile",
    "DamagedPdfError",
    "ImportRunningError",
    "LockedPdfError",
    "NotAPdfError",
    "PdfImports",
    "PdfRefusedError",
    "PdfTooLargeError",
    "ScannedPdfError",
]

_MAX_NAME = 200


class PdfImports:
    """Every method takes the owner, and touches only that account's things."""

    def __init__(self, database: Database, folder: Path) -> None:
        self._database = database
        # Kept beside the images, so backup, the storage limit and deleting an
        # account cover them.
        self._files = ImageFiles(folder)

    async def add(
        self, owner: AccountId, file_name: str, data: bytes, *, cloud_allowed: bool
    ) -> ImportReport:
        """All of it or nothing. The report takes the place of the last one.

        Raises PdfRefusedError, or ImportRunningError while a folder is read.
        """
        if len(data) > MAX_PDF_BYTES:
            raise PdfTooLargeError
        name = _name_of(file_name)
        read = await asyncio.to_thread(read_pdf, data)
        digest = sha256(data).hexdigest()
        file_id = uuid4()
        try:
            async with self._database.transaction() as session:
                await runs.lock_owner(session, owner)
                if await runs.running(session, owner):
                    raise ImportRunningError
                report = ImportReport(
                    file_name=name,
                    cloud_allowed=cloud_allowed,
                    state=ImportState.DONE,
                    total=1,
                    done=1,
                    started_at=datetime.now(UTC),
                )
                kept = await repository.by_words(session, owner, digest)
                if kept is not None:
                    added = _added(kept.note_id, kept.id, read)
                    report = report.model_copy(update={"already_here": 1, "pdf": added})
                else:
                    note_id = await _store_note(session, owner, read, report)
                    session.add(
                        AttachedFileRow(
                            id=file_id,
                            owner_id=owner,
                            note_id=note_id,
                            name=name,
                            sha256=digest,
                            created_at=report.started_at,
                        )
                    )
                    await self._files.write(owner, file_id, data)
                    added = _added(note_id, file_id, read)
                    report = report.model_copy(update={"notes_added": 1, "pdf": added})
                await runs.start_run(session, owner, uuid4(), report)
        except BaseException:
            # The database has undone its part. The file is undone here.
            await self._files.remove(owner, file_id)
            raise
        return await self._named(owner, report)

    async def _named(self, owner: AccountId, report: ImportReport) -> ImportReport:
        """With the note's name, which the stored report does not hold."""
        pdf = report.pdf
        if pdf is None:
            return report
        names = await NoteReferences(self._database).names(owner, [pdf.note_id])
        named = pdf.model_copy(update={"name": names.get(pdf.note_id, "")})
        return report.model_copy(update={"pdf": named})

    async def of_note(self, owner: AccountId, note_id: UUID) -> list[AttachedFile]:
        async with self._database.transaction() as session:
            rows = await repository.of_note(session, owner, note_id)
        return [_file(row) for row in rows]

    async def read(
        self, owner: AccountId, file_id: UUID
    ) -> tuple[AttachedFile, bytes] | None:
        async with self._database.transaction() as session:
            row = await repository.by_id(session, owner, file_id)
        data = await self._files.read(owner, file_id) if row else None
        return None if row is None or data is None else (_file(row), data)


async def _store_note(
    session: AsyncSession, owner: AccountId, read: PdfText, report: ImportReport
) -> UUID:
    title = PurePosixPath(report.file_name).stem
    blocks = [paragraph(lines(block)) for block in read.blocks]
    setting = (
        PrivacySetting.DEFAULT if report.cloud_allowed else PrivacySetting.LOCAL_ONLY
    )
    incoming = IncomingNote(
        note_id=uuid4(),
        content=node("doc", [heading(1, [text(title)]), *blocks]),
        created_at=report.started_at,
        edited_at=report.started_at,
        day=None,
        setting=setting,
    )
    return (await receive_note(session, owner, incoming)).note_id


def _added(note_id: UUID, file_id: UUID, read: PdfText) -> PdfAdded:
    return PdfAdded(
        note_id=note_id,
        file_id=file_id,
        pages=read.pages,
        pages_with_text=read.pages_with_text,
    )


def _name_of(file_name: str) -> str:
    """The file's own name, without folders or characters that cannot be kept."""
    last = PurePosixPath(file_name.replace("\\", "/")).name
    clean = "".join(character for character in last if character.isprintable())
    return clean.strip()[-_MAX_NAME:] or "document.pdf"


def _file(row: AttachedFileRow) -> AttachedFile:
    return AttachedFile(
        id=row.id,
        note_id=row.note_id,
        name=row.name,
        sha256=row.sha256,
        created_at=row.created_at,
    )
