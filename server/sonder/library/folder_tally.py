"""Takes one file of a zip in, and counts what came of it."""

from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from pathlib import PurePosixPath
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.library import folder_import_repository as repository
from sonder.library import repository as images
from sonder.library.files import ImageFiles
from sonder.library.folder_import_schemas import (
    MAX_MISSING_LISTED,
    ImportReport,
    Missing,
    Problem,
    ProblemReason,
)
from sonder.library.folder_import_tables import ImportedFileRow
from sonder.library.folder_note import Choices, file_note
from sonder.library.folder_refs import Contents, References
from sonder.library.folder_zip import MarkdownFile, read_picture
from sonder.library.tables import ImageRow
from sonder.notes.incoming_service import Arrival, IncomingNote, receive_note


@dataclass(frozen=True)
class Run:
    owner: AccountId
    run_id: UUID
    choices: Choices
    files: ImageFiles


def with_added(report: ImportReport, *, journal: bool) -> ImportReport:
    if journal:
        count = report.journal_pages_added + 1
        return report.model_copy(update={"journal_pages_added": count})
    return report.model_copy(update={"notes_added": report.notes_added + 1})


def with_already_here(report: ImportReport) -> ImportReport:
    return report.model_copy(update={"already_here": report.already_here + 1})


def with_missing(report: ImportReport, missing: list[Missing]) -> ImportReport:
    listed = (*report.missing, *missing)[:MAX_MISSING_LISTED]
    total = report.missing_total + len(missing)
    return report.model_copy(update={"missing": listed, "missing_total": total})


def with_problem(
    report: ImportReport,
    path: str,
    reason: ProblemReason,
    note_id: UUID | None = None,
    day: date | None = None,
) -> ImportReport:
    problem = Problem(path=path, reason=reason, note_id=note_id, day=day)
    return report.model_copy(update={"not_imported": (*report.not_imported, problem)})


def fingerprint(value: str) -> str:
    return sha256(value.encode("utf-8", "surrogatepass")).hexdigest()


async def take_in(
    session: AsyncSession,
    run: Run,
    contents: Contents,
    file: MarkdownFile,
    report: ImportReport,
) -> ImportReport:
    """The report with this file counted. Running it again counts the same."""
    path_hash = fingerprint(file.path)
    known = await repository.by_path(session, run.owner, path_hash)
    if known is not None:
        return _seen(known, run, file, report)
    name_hash = fingerprint(PurePosixPath(file.path).name)
    if await repository.moved_from(
        session, run.owner, name_hash, file.sha256, run.run_id
    ):
        return with_already_here(report)
    refs = References(contents, file.path)
    note = file_note(file.path, file.text, file.zipped_at, run.choices, refs).incoming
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
    await _keep_pictures(session, run, contents, received.note_id, refs)
    return with_added(report, journal=note.day is not None)


async def _keep_pictures(
    session: AsyncSession,
    run: Run,
    contents: Contents,
    note_id: UUID,
    refs: References,
) -> None:
    """A picture another note of this run shows is kept already."""
    for picture in refs.pictures.values():
        if await images.by_id(session, run.owner, picture.image_id) is not None:
            continue
        data = read_picture(contents.archive, picture.entry)
        row = ImageRow(
            id=picture.image_id,
            owner_id=run.owner,
            note_id=note_id,
            content_type=picture.kind,
            sha256=sha256(data).hexdigest(),
        )
        await images.add_if_new(session, row)
        await run.files.write(run.owner, picture.image_id, data)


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
        path_hash=fingerprint(file.path),
        name_hash=fingerprint(PurePosixPath(file.path).name),
        sha256=file.sha256,
        note_id=note_id,
        run_id=run.run_id,
        added=added,
        journal=note.day is not None,
        imported_at=run.choices.now,
    )
