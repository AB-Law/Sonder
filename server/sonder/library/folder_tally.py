"""Takes one file of a zip in, and counts what came of it."""

from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from pathlib import PurePosixPath
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.library import folder_import_repository as repository
from sonder.library.folder_import_schemas import (
    ImportReport,
    Problem,
    ProblemReason,
)
from sonder.library.folder_import_tables import ImportedFileRow
from sonder.library.folder_note import Choices, incoming_note
from sonder.library.folder_zip import MarkdownFile
from sonder.notes.incoming_service import Arrival, IncomingNote, receive_note


@dataclass(frozen=True)
class Run:
    owner: AccountId
    run_id: UUID
    choices: Choices


def with_added(report: ImportReport, *, journal: bool) -> ImportReport:
    if journal:
        count = report.journal_pages_added + 1
        return report.model_copy(update={"journal_pages_added": count})
    return report.model_copy(update={"notes_added": report.notes_added + 1})


def with_already_here(report: ImportReport) -> ImportReport:
    return report.model_copy(update={"already_here": report.already_here + 1})


def with_problem(
    report: ImportReport,
    path: str,
    reason: ProblemReason,
    note_id: UUID | None = None,
    day: date | None = None,
) -> ImportReport:
    problem = Problem(path=path, reason=reason, note_id=note_id, day=day)
    return report.model_copy(update={"not_imported": (*report.not_imported, problem)})


def _hash(value: str) -> str:
    return sha256(value.encode("utf-8", "surrogatepass")).hexdigest()


async def take_in(
    session: AsyncSession,
    run: Run,
    file: MarkdownFile,
    zipped_at: tuple[int, ...],
    report: ImportReport,
) -> ImportReport:
    """The report with this file counted. Running it again counts the same."""
    path_hash = _hash(file.path)
    known = await repository.by_path(session, run.owner, path_hash)
    if known is not None:
        return _seen(known, run, file, report)
    name_hash = _hash(PurePosixPath(file.path).name)
    if await repository.moved_from(
        session, run.owner, name_hash, file.sha256, run.run_id
    ):
        return with_already_here(report)
    note = incoming_note(file.path, file.text, zipped_at, run.choices)
    received = await receive_note(session, run.owner, note)
    if received.arrival is Arrival.CHANGED:
        return with_problem(report, file.path, ProblemReason.CHANGED, received.note_id)
    if received.arrival is Arrival.DAY_HAS_PAGE:
        return with_problem(
            report, file.path, ProblemReason.DAY_HAS_PAGE, received.note_id, note.day
        )
    added = received.arrival is Arrival.ADDED
    session.add(_row(run, file, note, received.note_id, added=added))
    if not added:
        return with_already_here(report)
    return with_added(report, journal=note.day is not None)


def _seen(
    known: ImportedFileRow, run: Run, file: MarkdownFile, report: ImportReport
) -> ImportReport:
    """A file at a path that came in before."""
    # This run added it, before it was stopped and started again.
    if known.run_id == run.run_id and known.added:
        return with_added(report, journal=known.journal)
    if known.sha256 == file.sha256:
        return with_already_here(report)
    return with_problem(report, file.path, ProblemReason.CHANGED, known.note_id)


def _row(
    run: Run,
    file: MarkdownFile,
    note: IncomingNote,
    note_id: UUID,
    *,
    added: bool,
) -> ImportedFileRow:
    return ImportedFileRow(
        owner_id=run.owner,
        path_hash=_hash(file.path),
        name_hash=_hash(PurePosixPath(file.path).name),
        sha256=file.sha256,
        note_id=note_id,
        run_id=run.run_id,
        added=added,
        journal=note.day is not None,
        imported_at=run.choices.now,
    )
