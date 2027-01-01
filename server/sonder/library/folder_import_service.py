"""Imports a zipped folder of Markdown. The public side of that feature.

See folder_import.md for the rules.
"""

import asyncio
import logging
from collections.abc import AsyncIterable
from dataclasses import replace
from datetime import UTC, datetime, tzinfo
from pathlib import Path, PurePosixPath
from uuid import UUID, uuid4
from zipfile import ZipFile, ZipInfo
from zoneinfo import ZoneInfo

from sqlalchemy.exc import DataError

from sonder.accounts.service import AccountId, Accounts
from sonder.database.service import Database, Job, account_lock, queue_job
from sonder.library import folder_import_repository as repository
from sonder.library.files import ImageFiles
from sonder.library.folder_connect import Connecting
from sonder.library.folder_import_schemas import (
    FOLDER_IMPORT_JOB,
    MAX_ZIP_BYTES,
    FolderRefusedError,
    ImportReport,
    ImportRunningError,
    ImportState,
    Missing,
    MissingKind,
    NoMarkdownError,
    NotAZipError,
    Problem,
    ProblemReason,
    ZipTooLargeError,
)
from sonder.library.folder_import_tables import ImportRunRow
from sonder.library.folder_note import Choices
from sonder.library.folder_plan import plan
from sonder.library.folder_refs import Contents
from sonder.library.folder_tally import Run, take_in, with_problem
from sonder.library.folder_zip import (
    UnreadableFileError,
    count_markdown,
    file_entries,
    markdown_entries,
    read_file,
    unpacked_bytes,
)
from sonder.library.storage_service import Storage, StorageFullError
from sonder.notes.service import NoteError, NoteReferences

__all__ = [
    "FOLDER_IMPORT_JOB",
    "MAX_ZIP_BYTES",
    "FolderImports",
    "FolderRefusedError",
    "ImportReport",
    "ImportRunningError",
    "ImportState",
    "Missing",
    "MissingKind",
    "NoMarkdownError",
    "NotAZipError",
    "Problem",
    "ProblemReason",
    "ZipTooLargeError",
]

logger = logging.getLogger(__name__)


class FolderImports:
    """Every method takes the owner, and touches only that account's things."""

    def __init__(
        self, database: Database, folder: Path, storage: Storage | None = None
    ) -> None:
        self._database = database
        self._accounts = Accounts(database)
        self._folder = folder
        self._storage = storage
        # Whose zip is arriving now.
        self._arriving: set[AccountId] = set()

    async def start(
        self,
        owner: AccountId,
        file_name: str,
        data: AsyncIterable[bytes],
        *,
        cloud_allowed: bool,
    ) -> ImportReport:
        """Keeps the zip and queues the work.

        Raises FolderRefusedError, or StorageFullError if it would not fit.
        """
        # One at a time, or uploads side by side would each fill the room.
        if owner in self._arriving:
            raise ImportRunningError
        self._arriving.add(owner)
        try:
            return await self._start(owner, file_name, data, cloud_allowed)
        finally:
            self._arriving.discard(owner)

    async def _start(
        self,
        owner: AccountId,
        file_name: str,
        data: AsyncIterable[bytes],
        cloud_allowed: bool,
    ) -> ImportReport:
        room = None if self._storage is None else await self._storage.room(owner)
        if room == 0:
            raise StorageFullError
        run_id = uuid4()
        zipped = self._zip(owner, run_id)
        try:
            await _save(zipped, data, room)
            report = ImportReport(
                file_name=PurePosixPath(file_name.replace("\\", "/")).name,
                cloud_allowed=cloud_allowed,
                state=ImportState.RUNNING,
                total=await asyncio.to_thread(count_markdown, zipped),
                started_at=datetime.now(UTC),
            )
            # The notes it makes stay, so what is unpacked must fit too.
            if (
                room is not None
                and await asyncio.to_thread(unpacked_bytes, zipped) > room
            ):
                raise StorageFullError
            async with self._database.transaction() as session:
                await repository.lock_owner(session, owner)
                if await repository.running(session, owner):
                    raise ImportRunningError
                await repository.start_run(session, owner, run_id, report)
                await queue_job(session, _job(owner, run_id))
        except BaseException:
            await asyncio.to_thread(zipped.unlink, missing_ok=True)
            raise
        return report

    async def last(self, owner: AccountId) -> ImportReport | None:
        """With each note's name as it is now."""
        async with self._database.transaction() as session:
            report = await repository.last_report(session, owner)
        return None if report is None else await self._named(owner, report)

    async def _named(self, owner: AccountId, report: ImportReport) -> ImportReport:
        wanted = {found.note_id for found in report.missing}
        if report.pdf is not None:
            wanted.add(report.pdf.note_id)
        if not wanted:
            return report
        names = await NoteReferences(self._database).names(owner, wanted)
        missing = tuple(
            found.model_copy(update={"name": names.get(found.note_id, "")})
            for found in report.missing
        )
        pdf = report.pdf
        if pdf is not None:
            pdf = pdf.model_copy(update={"name": names.get(pdf.note_id, "")})
        return report.model_copy(update={"missing": missing, "pdf": pdf})

    async def resume(self, owner: AccountId) -> None:
        """Queues an import again that a stopped worker left half done."""
        async with self._database.transaction() as session:
            run_id = await repository.running(session, owner)
            if run_id is not None:
                await queue_job(session, _job(owner, run_id))

    async def run(self, owner: AccountId, run_id: UUID) -> None:
        """Reads the zip, one file and one transaction at a time.

        Safe to run twice: a file that is in already is not added again.
        """
        zipped = self._zip(owner, run_id)
        try:
            report = await self._read_all(owner, run_id, zipped)
            state = ImportState.DONE
        except Exception as error:
            # Only the kind of error: its message could hold the writing.
            logger.error("An import stopped: %s", type(error).__name__)
            report, state = None, ImportState.FAILED
        await self._end(owner, run_id, state, report)
        await asyncio.to_thread(zipped.unlink, missing_ok=True)

    def _zip(self, owner: AccountId, run_id: UUID) -> Path:
        return waiting_folder(self._folder, owner) / f"{run_id}.zip"

    async def _read_all(
        self, owner: AccountId, run_id: UUID, zipped: Path
    ) -> ImportReport | None:
        """None if this run is over, or another has taken its place."""
        report = await self._running_report(owner, run_id)
        if report is None:
            return None
        zone = await self._zone(owner)
        # The run's own time, so that reading a file again gives the same dates.
        choices = Choices(report.cloud_allowed, zone, report.started_at, run_id)
        run = Run(owner, run_id, choices, ImageFiles(self._folder))
        # Counted again from the start, if this run was stopped part way.
        report = ImportReport(
            file_name=report.file_name,
            cloud_allowed=report.cloud_allowed,
            state=ImportState.RUNNING,
            total=report.total,
            started_at=report.started_at,
        )
        with ZipFile(zipped) as archive:
            contents = Contents(archive, file_entries(archive), run_id)
            planned = await plan(self._database, run, contents)
            contents = replace(contents, targets=planned.targets)
            for entry in markdown_entries(archive):
                report = report.model_copy(update={"done": report.done + 1})
                report = await self._one(run, contents, entry, report)
            connecting = Connecting(self._database, run, contents, planned)
            return await connecting.connect(report)

    async def _one(
        self, run: Run, contents: Contents, entry: ZipInfo, report: ImportReport
    ) -> ImportReport:
        """A file that cannot be taken in is named, and the rest go on."""
        try:
            file = await asyncio.to_thread(read_file, contents.archive, entry)
            async with self._database.transaction() as session:
                row = await repository.run_of(session, run.owner)
                if row is None or not _is_running(row, run.run_id):
                    return report
                counted = await take_in(session, run, contents, file, report)
                repository.store(row, counted)
            return counted
        except UnreadableFileError as error:
            return with_problem(report, entry.filename, error.reason)
        except (NoteError, DataError, ValueError, RecursionError):
            return with_problem(report, entry.filename, ProblemReason.DAMAGED)

    async def _running_report(
        self, owner: AccountId, run_id: UUID
    ) -> ImportReport | None:
        async with self._database.transaction() as session:
            if await repository.running(session, owner) != run_id:
                return None
            return await repository.last_report(session, owner)

    async def _end(
        self,
        owner: AccountId,
        run_id: UUID,
        state: ImportState,
        report: ImportReport | None,
    ) -> None:
        async with self._database.transaction() as session:
            row = await repository.run_of(session, owner)
            if row is None or not _is_running(row, run_id):
                return
            last = report or ImportReport.model_validate(row.report)
            repository.store(row, last.model_copy(update={"state": state}))

    async def _zone(self, owner: AccountId) -> tzinfo:
        name = (await self._accounts.preferences(owner)).time_zone
        return ZoneInfo(name) if name else UTC


def waiting_folder(folder: Path, owner: AccountId) -> Path:
    """The zips wait here until they are read, then they are deleted."""
    return folder / "imports" / str(int(owner))


def _is_running(row: ImportRunRow, run_id: UUID) -> bool:
    return row.run_id == run_id and row.state == ImportState.RUNNING.value


def _job(owner: AccountId, run_id: UUID) -> Job:
    arguments = {"owner_id": str(owner), "run_id": str(run_id)}
    return Job(FOLDER_IMPORT_JOB, arguments, lock=account_lock(owner))


async def _save(target: Path, data: AsyncIterable[bytes], room: int | None) -> None:
    """Writes as it arrives, and stops at the limit."""
    await asyncio.to_thread(target.parent.mkdir, parents=True, exist_ok=True)
    size = 0
    with await asyncio.to_thread(target.open, "wb") as made:
        async for chunk in data:
            size += len(chunk)
            if size > MAX_ZIP_BYTES:
                raise ZipTooLargeError
            if room is not None and size > room:
                raise StorageFullError
            await asyncio.to_thread(made.write, chunk)
